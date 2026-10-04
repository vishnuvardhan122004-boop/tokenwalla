from django.contrib import admin
from .models import Booking, BookingMessage

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display  = ('token', 'user', 'doctor', 'hospital', 'date', 'slot', 'status', 'amount')
    list_filter   = ('status', 'date')
    search_fields = ('token', 'user__username', 'doctor__name')


@admin.register(BookingMessage)
class BookingMessageAdmin(admin.ModelAdmin):
    """Support's view of a conversation — read-only on purpose.

    Someone has to be able to answer "what did the hospital actually tell this
    patient?", and that is the whole job here. Editing is off because a chat log
    whose text can be changed after the fact is no longer evidence of anything;
    an admin who needs to reply does it through the API, which stamps a sender
    and a timestamp like every other message.
    """
    list_display  = ('created', 'booking', 'sender_role', 'short_body', 'read_at')
    list_filter   = ('sender_role', 'created')
    search_fields = ('body', 'booking__token', 'booking__user__username')
    readonly_fields = ('booking', 'sender', 'sender_role', 'body', 'read_at', 'created')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @admin.display(description='Message')
    def short_body(self, obj):
        return obj.body[:80] + ('…' if len(obj.body) > 80 else '')
