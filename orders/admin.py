from django.contrib import admin
from .models import Order

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_no', 'buyer', 'seller', 'total_price', 'status', 'created_at']
    list_filter = ['status']
    search_fields = ['order_no']
    readonly_fields = ['order_no']
