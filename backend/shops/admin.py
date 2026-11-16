from django.contrib import admin
from .models import ShopProfile


@admin.register(ShopProfile)
class ShopProfileAdmin(admin.ModelAdmin):
    list_display = ('shop_name', 'owner_name', 'city', 'shop_type', 'status', 'created')
    list_filter  = ('status', 'shop_type')
    search_fields = ('shop_name', 'owner_name', 'user__mobile')
