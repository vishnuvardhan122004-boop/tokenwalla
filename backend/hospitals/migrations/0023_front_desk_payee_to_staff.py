"""Copy each hospital's saved front-desk payee into its Staff list (ROADMAP 92).

The website and app no longer show the front-desk person's boxes (name, UPI,
WhatsApp), and with STAFF_NAMED_ONLY on a reward goes only to a named staff
member. A hospital that saved a front-desk person before therefore had someone
who could no longer be picked at the desk. This adds that person as a
HospitalStaff row: same name, UPI and phone.

Data only, and additive: it creates rows and changes nothing else. The
hospital's own incentive_* fields stay as they are, so a ledger row or payout
that reads them is untouched, and the old code runs fine with the new rows
(Railway migrates before it deploys). It is safe to run twice: a hospital that
already has a live staff member on the same UPI is skipped.

- Only a hospital with a non-blank incentive UPI is copied (no UPI, nobody to pay).
- No name → "Front desk".
- The phone is copied when it is a valid mobile that no live staff member uses;
  otherwise it is left blank and the hospital is asked for one on the next edit.
- Each copied person gets a random 4-digit PIN, stored hashed and never shown.
  The hospital taps Reset PIN if that person wants "My earnings".
- Reverse does nothing: a copied person may already have bookings credited to
  them, and deleting them would take those away.
"""
import re
import secrets

from django.contrib.auth.hashers import make_password
from django.db import migrations

# Frozen copies of hospitals.desk_staff.normalize_mobile and tokenwalla.utils.MOBILE_RE,
# so this migration means the same thing whatever those become.
MOBILE_RE = re.compile(r'^[6-9][0-9]{9}$')


def _mobile(value):
    digits = ''.join(ch for ch in str(value or '') if ch.isdigit())
    if len(digits) == 12 and digits.startswith('91'):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith('0'):
        digits = digits[1:]
    return digits if MOBILE_RE.fullmatch(digits) else ''


def copy_payees(apps, schema_editor):
    Hospital = apps.get_model('hospitals', 'Hospital')
    HospitalStaff = apps.get_model('hospitals', 'HospitalStaff')
    for h in Hospital.objects.exclude(incentive_upi='').iterator():
        upi = (h.incentive_upi or '').strip()
        if not upi:
            continue
        live = HospitalStaff.objects.filter(hospital_id=h.pk, deleted_at__isnull=True)
        if live.filter(upi__iexact=upi).exists():
            continue
        phone = _mobile(h.incentive_phone)
        if phone and live.filter(phone=phone).exists():
            phone = ''
        HospitalStaff.objects.create(
            hospital_id=h.pk,
            name=(h.incentive_name or '').strip()[:100] or 'Front desk',
            upi=upi,
            upi_changed_at=h.incentive_upi_changed_at,
            phone=phone,
            pin_hash=make_password(f'{secrets.randbelow(10000):04d}'),
            active=True,
        )


class Migration(migrations.Migration):

    dependencies = [
        ('hospitals', '0022_self_checkin_enabled'),
    ]

    operations = [
        migrations.RunPython(copy_payees, migrations.RunPython.noop),
    ]
