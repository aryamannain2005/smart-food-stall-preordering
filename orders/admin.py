from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    User, FoodStall, Category, MenuItem, TimeSlot,
    Order, OrderItem, DemandTracking, Cart, CartItem,
    Favorite, Review, Notification, Payment
)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'phone_number', 'is_stall_owner', 'is_staff']
    list_filter = ['is_stall_owner', 'is_staff', 'is_active']
    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {'fields': ('phone_number', 'is_stall_owner', 'preferred_stall')}),
    )


@admin.register(FoodStall)
class FoodStallAdmin(admin.ModelAdmin):
    list_display = ['name', 'location', 'owner', 'is_active', 'opening_time', 'closing_time']
    list_filter = ['is_active', 'location']
    search_fields = ['name', 'location']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name']


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'stall', 'category', 'price', 'is_available', 'is_vegetarian']
    list_filter = ['stall', 'category', 'is_available', 'is_vegetarian', 'is_vegan']
    search_fields = ['name', 'description']


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ['stall', 'date', 'start_time', 'end_time', 'current_orders', 'max_orders', 'is_available']
    list_filter = ['stall', 'date', 'is_available']
    date_hierarchy = 'date'


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['subtotal']
    
    def subtotal(self, obj):
        return obj.subtotal


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'stall', 'status', 'payment_status', 'total_amount', 'created_at']
    list_filter = ['status', 'payment_status', 'stall', 'created_at']
    search_fields = ['user__username', 'id']
    date_hierarchy = 'created_at'
    inlines = [OrderItemInline]
    
    actions = ['mark_as_preparing', 'mark_as_ready', 'mark_as_completed']
    
    def mark_as_preparing(self, request, queryset):
        queryset.update(status='preparing')
    mark_as_preparing.short_description = 'Mark selected orders as Preparing'
    
    def mark_as_ready(self, request, queryset):
        queryset.update(status='ready')
    mark_as_ready.short_description = 'Mark selected orders as Ready'
    
    def mark_as_completed(self, request, queryset):
        queryset.update(status='completed')
    mark_as_completed.short_description = 'Mark selected orders as Completed'


@admin.register(DemandTracking)
class DemandTrackingAdmin(admin.ModelAdmin):
    list_display = ['stall', 'date', 'hour', 'order_count', 'total_revenue', 'peak_indicator']
    list_filter = ['stall', 'date', 'peak_indicator']
    date_hierarchy = 'date'


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['user', 'item_count', 'total', 'updated_at']
    
    def item_count(self, obj):
        return obj.item_count
    
    def total(self, obj):
        return obj.total


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'menu_item', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'menu_item__name']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['user', 'stall', 'rating', 'food_quality', 'service_quality', 'created_at']
    list_filter = ['rating', 'stall', 'created_at']
    search_fields = ['user__username', 'comment']
    date_hierarchy = 'created_at'


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'notification_type', 'title', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['user__username', 'title', 'message']
    date_hierarchy = 'created_at'
    actions = ['mark_as_read']
    
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
    mark_as_read.short_description = 'Mark selected notifications as read'


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['order', 'payment_method', 'amount', 'status', 'payment_date', 'created_at']
    list_filter = ['payment_method', 'status', 'created_at']
    search_fields = ['order__id', 'transaction_id']
    date_hierarchy = 'created_at'
