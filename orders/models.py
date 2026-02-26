from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from datetime import timedelta
import json


class User(AbstractUser):
    """Extended User model for food stall system"""
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    is_stall_owner = models.BooleanField(default=False)
    preferred_stall = models.ForeignKey(
        'FoodStall', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='preferred_by_users'
    )
    
    def __str__(self):
        return self.username


class FoodStall(models.Model):
    """Model representing a food stall"""
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=200)
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='owned_stalls',
        null=True, blank=True
    )
    is_active = models.BooleanField(default=True)
    opening_time = models.TimeField(default='09:00')
    closing_time = models.TimeField(default='21:00')
    average_preparation_time = models.IntegerField(default=15)  # in minutes
    max_orders_per_slot = models.IntegerField(default=10)
    image = models.ImageField(upload_to='stall_images/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name
    
    def get_current_queue_length(self):
        """Get number of pending orders"""
        return self.orders.filter(
            status__in=['pending', 'confirmed', 'preparing']
        ).count()
    
    def get_estimated_wait_time(self):
        """Calculate estimated wait time based on queue"""
        queue_length = self.get_current_queue_length()
        return queue_length * self.average_preparation_time


class Category(models.Model):
    """Food category model"""
    name = models.CharField(max_length=50)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='category_images/', blank=True, null=True)
    
    class Meta:
        verbose_name_plural = 'Categories'
    
    def __str__(self):
        return self.name


class MenuItem(models.Model):
    """Model representing a food item"""
    stall = models.ForeignKey(
        FoodStall, on_delete=models.CASCADE, related_name='menu_items'
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='items'
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    preparation_time = models.IntegerField(default=10)  # in minutes
    is_available = models.BooleanField(default=True)
    is_vegetarian = models.BooleanField(default=False)
    is_vegan = models.BooleanField(default=False)
    calories = models.IntegerField(null=True, blank=True)
    image = models.ImageField(upload_to='menu_images/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} - {self.stall.name}"


class TimeSlot(models.Model):
    """Model for available pickup time slots"""
    stall = models.ForeignKey(
        FoodStall, on_delete=models.CASCADE, related_name='time_slots'
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    max_orders = models.IntegerField(default=10)
    current_orders = models.IntegerField(default=0)
    is_available = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['stall', 'date', 'start_time']
        ordering = ['date', 'start_time']
    
    def __str__(self):
        return f"{self.stall.name} - {self.date} {self.start_time}-{self.end_time}"
    
    @property
    def slots_remaining(self):
        return self.max_orders - self.current_orders
    
    @property
    def is_full(self):
        return self.current_orders >= self.max_orders


class Order(models.Model):
    """Model representing a customer order"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('preparing', 'Preparing'),
        ('ready', 'Ready for Pickup'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('refunded', 'Refunded'),
    ]
    
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='orders'
    )
    stall = models.ForeignKey(
        FoodStall, on_delete=models.CASCADE, related_name='orders'
    )
    time_slot = models.ForeignKey(
        TimeSlot, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='orders'
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending'
    )
    payment_status = models.CharField(
        max_length=20, choices=PAYMENT_STATUS, default='pending'
    )
    total_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )
    special_instructions = models.TextField(blank=True)
    estimated_ready_time = models.DateTimeField(null=True, blank=True)
    actual_ready_time = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Order #{self.id} - {self.user.username}"
    
    def calculate_total(self):
        """Calculate total order amount"""
        total = sum(item.subtotal for item in self.items.all())
        self.total_amount = total
        self.save()
        return total
    
    def get_estimated_preparation_time(self):
        """Get total estimated preparation time"""
        return sum(item.menu_item.preparation_time * item.quantity 
                   for item in self.items.all())


class OrderItem(models.Model):
    """Model representing an item in an order"""
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name='items'
    )
    menu_item = models.ForeignKey(
        MenuItem, on_delete=models.CASCADE, related_name='order_items'
    )
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    special_requests = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name}"
    
    @property
    def subtotal(self):
        return self.unit_price * self.quantity
    
    def save(self, *args, **kwargs):
        if not self.unit_price:
            self.unit_price = self.menu_item.price
        super().save(*args, **kwargs)


class DemandTracking(models.Model):
    """Model for tracking food demand and analytics"""
    stall = models.ForeignKey(
        FoodStall, on_delete=models.CASCADE, related_name='demand_records'
    )
    date = models.DateField()
    hour = models.IntegerField()  # 0-23
    order_count = models.IntegerField(default=0)
    total_revenue = models.DecimalField(
        max_digits=12, decimal_places=2, default=0
    )
    average_wait_time = models.IntegerField(default=0)  # in minutes
    peak_indicator = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ['stall', 'date', 'hour']
        ordering = ['date', 'hour']
    
    def __str__(self):
        return f"{self.stall.name} - {self.date} Hour:{self.hour}"
    
    @classmethod
    def record_order(cls, order):
        """Record an order for demand tracking"""
        now = timezone.now()
        record, created = cls.objects.get_or_create(
            stall=order.stall,
            date=now.date(),
            hour=now.hour,
            defaults={'order_count': 0, 'total_revenue': 0}
        )
        record.order_count += 1
        record.total_revenue += order.total_amount
        record.save()
        
        # Update peak indicator
        cls.update_peak_indicators(order.stall, now.date())
        return record
    
    @classmethod
    def update_peak_indicators(cls, stall, date):
        """Update peak hour indicators for a stall on a given date"""
        records = cls.objects.filter(stall=stall, date=date)
        if records.exists():
            avg_orders = records.aggregate(
                avg=models.Avg('order_count')
            )['avg'] or 0
            threshold = avg_orders * 1.5  # 50% above average is peak
            
            for record in records:
                record.peak_indicator = record.order_count > threshold
                record.save()
    
    @classmethod
    def get_peak_hours(cls, stall, days=7):
        """Get peak hours for a stall over the last N days"""
        start_date = timezone.now().date() - timedelta(days=days)
        records = cls.objects.filter(
            stall=stall,
            date__gte=start_date,
            peak_indicator=True
        ).values('hour').annotate(
            count=models.Count('id')
        ).order_by('-count')[:5]
        
        return [r['hour'] for r in records]


class Cart(models.Model):
    """Shopping cart model"""
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='cart'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Cart - {self.user.username}"
    
    @property
    def total(self):
        return sum(item.subtotal for item in self.items.all())
    
    @property
    def item_count(self):
        return sum(item.quantity for item in self.items.all())
    
    def clear(self):
        self.items.all().delete()


class CartItem(models.Model):
    """Cart item model"""
    cart = models.ForeignKey(
        Cart, on_delete=models.CASCADE, related_name='items'
    )
    menu_item = models.ForeignKey(
        MenuItem, on_delete=models.CASCADE
    )
    quantity = models.PositiveIntegerField(default=1)
    special_requests = models.TextField(blank=True)
    
    class Meta:
        unique_together = ['cart', 'menu_item']
    
    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name}"
    
    @property
    def subtotal(self):
        return self.menu_item.price * self.quantity


class Favorite(models.Model):
    """User's favorite menu items"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'menu_item']
    
    def __str__(self):
        return f"{self.user.username} - {self.menu_item.name}"


class Review(models.Model):
    """Order reviews and ratings"""
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]
    
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='review')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    stall = models.ForeignKey(FoodStall, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(choices=RATING_CHOICES)
    food_quality = models.IntegerField(choices=RATING_CHOICES, null=True, blank=True)
    service_quality = models.IntegerField(choices=RATING_CHOICES, null=True, blank=True)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.stall.name} ({self.rating}★)"


class Notification(models.Model):
    """User notifications"""
    NOTIFICATION_TYPES = [
        ('order_confirmed', 'Order Confirmed'),
        ('order_preparing', 'Order Being Prepared'),
        ('order_ready', 'Order Ready'),
        ('order_completed', 'Order Completed'),
        ('order_cancelled', 'Order Cancelled'),
        ('promotion', 'Promotion'),
        ('system', 'System Notification'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    order = models.ForeignKey(Order, on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"


class Payment(models.Model):
    """Payment tracking"""
    PAYMENT_METHODS = [
        ('cash', 'Cash on Pickup'),
        ('card', 'Credit/Debit Card'),
        ('upi', 'UPI'),
        ('wallet', 'Digital Wallet'),
    ]
    
    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='payment')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cash')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    payment_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Payment for Order #{self.order.id} - {self.status}"
