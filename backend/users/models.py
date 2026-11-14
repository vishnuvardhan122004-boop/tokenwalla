import uuid
from datetime import timedelta

from django.contrib.auth.models import AbstractUser
from django.db import IntegrityError, models, transaction
from django.utils import timezone


class RateCounter(models.Model):
    """A counter that is atomic no matter which cache backend is configured.

    The OTP attempt cap and the daily SMS-send cap used to live in the cache and
    rely on ``cache.incr()`` being atomic. That is only true on Redis —
    ``DatabaseCache`` inherits ``BaseCache.incr``, which is a read-modify-write:

        value = self.get(key); self.set(key, value + delta)

    It didn't matter while gunicorn ran a single sync worker, because requests
    were strictly serialised and the race was impossible. Moving to 3 workers ×
    4 threads made 12 requests concurrent, so parallel wrong guesses could each
    read the same count before any of them wrote back and slip past the cap.

    Keeping this in the database instead of the cache means the guarantee no
    longer depends on which backend happens to be configured — these caps are a
    security control and should not quietly weaken because an env var changed.

    Rows are keyed per subject (one per phone number), so the table stays small
    and self-limiting; a window that has expired is reset in place rather than
    accumulating new rows.
    """

    key        = models.CharField(max_length=200, unique=True)
    count      = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField()

    class Meta:
        indexes = [models.Index(fields=['expires_at'], name='idx_ratecounter_expires')]

    def __str__(self):
        return f'{self.key} = {self.count} (until {self.expires_at:%Y-%m-%d %H:%M})'

    @classmethod
    def bump(cls, key, *, limit, window_seconds):
        """Count one event against `key`. Returns (allowed, count_after).

        `allowed` is False once the count for the current window exceeds
        `limit`. The row is locked with select_for_update() for the read and the
        write, so concurrent callers are serialised and cannot both observe the
        same pre-increment value.

        The window is rolling from the FIRST event, not refreshed on later ones
        — matching the previous cache-timeout behaviour, so a caller cannot hold
        themselves out of a reset by continuing to hammer the endpoint.
        """
        now     = timezone.now()
        expires = now + timedelta(seconds=window_seconds)

        # Two attempts: a concurrent create can lose the unique-key race, in
        # which case the row now exists and the second pass takes the lock path.
        for _ in range(2):
            try:
                with transaction.atomic():
                    obj, created = cls.objects.get_or_create(
                        key=key, defaults={'count': 1, 'expires_at': expires},
                    )
                    if created:
                        return 1 <= limit, 1

                    locked = cls.objects.select_for_update().get(pk=obj.pk)
                    if locked.expires_at <= now:
                        # Window elapsed — start a fresh one.
                        locked.count, locked.expires_at = 1, expires
                    else:
                        locked.count += 1
                    locked.save(update_fields=['count', 'expires_at'])
                    return locked.count <= limit, locked.count
            except IntegrityError:
                continue

        # Both passes lost the race, which should not happen. Fail CLOSED: a
        # counter that can't be read is not a reason to allow the request.
        return False, limit + 1

    @classmethod
    def reset(cls, key):
        cls.objects.filter(key=key).delete()

    @classmethod
    def purge_expired(cls):
        """Housekeeping — safe to call from anywhere, deletes nothing in use."""
        return cls.objects.filter(expires_at__lte=timezone.now()).delete()[0]


class User(AbstractUser):
    mobile = models.CharField(max_length=15, unique=True)
    role   = models.CharField(max_length=20,
               choices=[('patient','Patient'),('hospital','Hospital'),('admin','Admin'),('shop','Shop')],
               default='patient')
    status = models.CharField(max_length=20, default='active')
    whatsapp_opt_in = models.BooleanField(default=True)
    USERNAME_FIELD  = 'mobile'
    REQUIRED_FIELDS = ['username']

    def __str__(self):
        return f"{self.username} ({self.mobile})"


class LoginSession(models.Model):
    """One signed-in device on a hospital account.

    A hospital is a single shared login — reception tablet, the doctor's phone,
    the owner's laptop — so "who is signed in" means the sessions on that one
    User. The id rides in every token as the `sid` claim (SimpleJWT copies it
    into each access token and keeps it through refresh rotation), and
    StatusAwareJWTAuthentication refuses a token whose session is revoked. That
    is what makes "sign out that device" take effect on the next request instead
    of when the 24h access token runs out. See users/sessions.py.

    Hospitals only. Patients and admins are minted tokens without a `sid` and
    never touch this table.
    """
    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user         = models.ForeignKey(User, on_delete=models.CASCADE, related_name='login_sessions')
    device       = models.CharField(max_length=120, blank=True)
    ip           = models.GenericIPAddressField(null=True, blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(default=timezone.now)
    # Moves with each refresh: the refresh token it last issued dies here, so a
    # session past this is gone even though nobody revoked it.
    expires_at   = models.DateTimeField()
    revoked_at   = models.DateTimeField(null=True, blank=True)
    # The Google link this device signed in with, if it did. Removing that link
    # signs these devices out (users/google_auth.py); a password login leaves it
    # NULL and is never touched by that. SET_NULL so the row outlives the link.
    google_identity = models.ForeignKey('GoogleIdentity', null=True, blank=True,
                                        on_delete=models.SET_NULL, related_name='sessions')

    def __str__(self):
        return f'{self.user_id} · {self.device or "unknown device"}'


class GoogleIdentity(models.Model):
    """A Google account that may sign in as `user`.

    Keyed on Google's `sub` (the account's permanent id), never on the email:
    Google lets an address change hands, and the `email` on a TokenWalla User was
    never verified by anyone. A row exists only once the person has also proved
    the account's mobile with an OTP (users/google_auth.py), so "signed in with
    Google" can never reach an account whose number they don't hold.

    A ForeignKey, not one-to-one, because a hospital is one shared login that
    several staff will each link their own Google account to (ROADMAP, the
    hospital slice). Patients only in the first slice.
    """
    sub          = models.CharField(max_length=255, unique=True)
    user         = models.ForeignKey(User, on_delete=models.CASCADE, related_name='google_identities')
    # Display only ("Signed in as rahul@gmail.com"), and only when Google says
    # it is verified. Nothing looks a user up by it.
    email        = models.EmailField(blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'{self.user_id} · {self.email or self.sub}'
