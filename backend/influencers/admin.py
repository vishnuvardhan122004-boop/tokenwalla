from django.contrib import admin
from .models import Influencer, InfluencerCommission


@admin.register(Influencer)
class InfluencerAdmin(admin.ModelAdmin):
    list_display = ('code', 'instagram_id', 'status', 'created')
    list_filter = ('status',)
    search_fields = ('code', 'instagram_id', 'user__mobile')


@admin.register(InfluencerCommission)
class InfluencerCommissionAdmin(admin.ModelAdmin):
    list_display = ('influencer', 'booking', 'amount', 'paid_at')
    list_filter = ('paid_at',)
