from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Count, Avg, Sum
from datetime import timedelta, datetime
import json

from .models import (
    User, FoodStall, MenuItem, Category, Order, OrderItem,
    TimeSlot, DemandTracking, Cart, CartItem
)
from .forms import UserRegistrationForm, UserLoginForm, OrderForm


# ============== Authentication Views ==============

def register_view(request):
    """User registration view"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Create cart for new user
            Cart.objects.create(user=user)
            login(request, user)
            messages.success(request, 'Registration successful! Welcome!')
            return redirect('home')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'orders/register.html', {'form': form})


def login_view(request):
    """User login view"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {user.username}!')
                next_url = request.GET.get('next', 'home')
                return redirect(next_url)
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = UserLoginForm()
    
    return render(request, 'orders/login.html', {'form': form})


def logout_view(request):
    """User logout view"""
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')


# ============== Main Views ==============

def home_view(request):
    """Home page with featured stalls and peak times"""
    stalls = FoodStall.objects.filter(is_active=True)[:6]
    categories = Category.objects.all()
    
    # Get peak hours info
    peak_hours_data = []
    for stall in stalls:
        peak_hours = DemandTracking.get_peak_hours(stall)
        peak_hours_data.append({
            'stall': stall,
            'peak_hours': peak_hours,
            'wait_time': stall.get_estimated_wait_time()
        })
    
    context = {
        'stalls': stalls,
        'categories': categories,
        'peak_hours_data': peak_hours_data,
    }
    return render(request, 'orders/home.html', context)


def stall_list_view(request):
    """List all food stalls"""
    stalls = FoodStall.objects.filter(is_active=True)
    
    # Add wait time and queue info
    stalls_data = []
    for stall in stalls:
        stalls_data.append({
            'stall': stall,
            'wait_time': stall.get_estimated_wait_time(),
            'queue_length': stall.get_current_queue_length(),
            'peak_hours': DemandTracking.get_peak_hours(stall)
        })
    
    return render(request, 'orders/stall_list.html', {'stalls_data': stalls_data})


def stall_detail_view(request, stall_id):
    """View stall details and menu"""
    stall = get_object_or_404(FoodStall, id=stall_id, is_active=True)
    menu_items = stall.menu_items.filter(is_available=True)
    categories = Category.objects.filter(items__stall=stall).distinct()
    
    # Get demand data
    peak_hours = DemandTracking.get_peak_hours(stall)
    wait_time = stall.get_estimated_wait_time()
    
    # Get available time slots for today and tomorrow
    today = timezone.now().date()
    tomorrow = today + timedelta(days=1)
    time_slots = TimeSlot.objects.filter(
        stall=stall,
        date__in=[today, tomorrow],
        is_available=True
    ).exclude(current_orders__gte=models.F('max_orders'))
    
    context = {
        'stall': stall,
        'menu_items': menu_items,
        'categories': categories,
        'peak_hours': peak_hours,
        'wait_time': wait_time,
        'time_slots': time_slots,
    }
    return render(request, 'orders/stall_detail.html', context)


def menu_view(request):
    """View all menu items across stalls"""
    items = MenuItem.objects.filter(is_available=True, stall__is_active=True)
    categories = Category.objects.all()
    
    # Filter by category
    category_id = request.GET.get('category')
    if category_id:
        items = items.filter(category_id=category_id)
    
    # Filter by dietary preferences
    if request.GET.get('vegetarian'):
        items = items.filter(is_vegetarian=True)
    if request.GET.get('vegan'):
        items = items.filter(is_vegan=True)
    
    context = {
        'items': items,
        'categories': categories,
        'selected_category': category_id,
    }
    return render(request, 'orders/menu.html', context)


# ============== Cart Views ==============

@login_required
def cart_view(request):
    """View shopping cart"""
    cart, created = Cart.objects.get_or_create(user=request.user)
    return render(request, 'orders/cart.html', {'cart': cart})


@login_required
def add_to_cart(request, item_id):
    """Add item to cart"""
    if request.method == 'POST':
        menu_item = get_object_or_404(MenuItem, id=item_id, is_available=True)
        cart, created = Cart.objects.get_or_create(user=request.user)
        
        quantity = int(request.POST.get('quantity', 1))
        special_requests = request.POST.get('special_requests', '')
        
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            menu_item=menu_item,
            defaults={'quantity': quantity, 'special_requests': special_requests}
        )
        
        if not created:
            cart_item.quantity += quantity
            cart_item.save()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'cart_count': cart.item_count,
                'message': f'{menu_item.name} added to cart'
            })
        
        messages.success(request, f'{menu_item.name} added to cart!')
        return redirect('stall_detail', stall_id=menu_item.stall.id)
    
    return redirect('menu')


@login_required
def update_cart(request, item_id):
    """Update cart item quantity"""
    if request.method == 'POST':
        cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        quantity = int(request.POST.get('quantity', 1))
        
        if quantity > 0:
            cart_item.quantity = quantity
            cart_item.save()
        else:
            cart_item.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            cart = request.user.cart
            return JsonResponse({
                'success': True,
                'cart_total': float(cart.total),
                'cart_count': cart.item_count
            })
    
    return redirect('cart')


@login_required
def remove_from_cart(request, item_id):
    """Remove item from cart"""
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    cart_item.delete()
    messages.info(request, 'Item removed from cart.')
    return redirect('cart')


# ============== Order Views ==============

@login_required
def checkout_view(request):
    """Checkout and place order"""
    cart = get_object_or_404(Cart, user=request.user)
    
    if cart.item_count == 0:
        messages.warning(request, 'Your cart is empty.')
        return redirect('menu')
    
    # Group items by stall
    stalls = {}
    for item in cart.items.all():
        stall = item.menu_item.stall
        if stall.id not in stalls:
            stalls[stall.id] = {
                'stall': stall,
                'items': [],
                'subtotal': 0
            }
        stalls[stall.id]['items'].append(item)
        stalls[stall.id]['subtotal'] += item.subtotal
    
    # Get available time slots
    today = timezone.now().date()
    tomorrow = today + timedelta(days=1)
    
    for stall_id, data in stalls.items():
        data['time_slots'] = TimeSlot.objects.filter(
            stall_id=stall_id,
            date__in=[today, tomorrow],
            is_available=True
        ).exclude(current_orders__gte=models.F('max_orders'))
    
    if request.method == 'POST':
        # Process order for each stall
        orders_created = []
        
        for stall_id, data in stalls.items():
            time_slot_id = request.POST.get(f'time_slot_{stall_id}')
            special_instructions = request.POST.get(f'instructions_{stall_id}', '')
            
            time_slot = None
            if time_slot_id:
                time_slot = get_object_or_404(TimeSlot, id=time_slot_id)
                time_slot.current_orders += 1
                time_slot.save()
            
            # Create order
            order = Order.objects.create(
                user=request.user,
                stall=data['stall'],
                time_slot=time_slot,
                special_instructions=special_instructions,
                total_amount=data['subtotal']
            )
            
            # Create order items
            for cart_item in data['items']:
                OrderItem.objects.create(
                    order=order,
                    menu_item=cart_item.menu_item,
                    quantity=cart_item.quantity,
                    unit_price=cart_item.menu_item.price,
                    special_requests=cart_item.special_requests
                )
            
            # Record for demand tracking
            DemandTracking.record_order(order)
            orders_created.append(order)
        
        # Clear cart
        cart.clear()
        
        messages.success(request, f'{len(orders_created)} order(s) placed successfully!')
        return redirect('order_history')
    
    context = {
        'cart': cart,
        'stalls': stalls,
    }
    return render(request, 'orders/checkout.html', context)


@login_required
def order_history_view(request):
    """View order history"""
    orders = Order.objects.filter(user=request.user)
    return render(request, 'orders/order_history.html', {'orders': orders})


@login_required
def order_detail_view(request, order_id):
    """View order details"""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'orders/order_detail.html', {'order': order})


@login_required
def order_tracking_view(request, order_id):
    """Track order status in real-time"""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'status': order.status,
            'status_display': order.get_status_display(),
            'estimated_ready_time': order.estimated_ready_time.isoformat() if order.estimated_ready_time else None,
        })
    
    return render(request, 'orders/order_tracking.html', {'order': order})


@login_required
def cancel_order(request, order_id):
    """Cancel an order"""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    if order.status in ['pending', 'confirmed']:
        order.status = 'cancelled'
        order.save()
        
        # Free up time slot
        if order.time_slot:
            order.time_slot.current_orders -= 1
            order.time_slot.save()
        
        messages.success(request, 'Order cancelled successfully.')
    else:
        messages.error(request, 'This order cannot be cancelled.')
    
    return redirect('order_history')


# ============== Demand Tracking Views ==============

def demand_dashboard_view(request):
    """Public dashboard showing demand and peak times"""
    stalls = FoodStall.objects.filter(is_active=True)
    
    dashboard_data = []
    for stall in stalls:
        peak_hours = DemandTracking.get_peak_hours(stall)
        
        # Get today's demand data
        today = timezone.now().date()
        today_demand = DemandTracking.objects.filter(
            stall=stall,
            date=today
        ).aggregate(
            total_orders=Sum('order_count'),
            avg_wait=Avg('average_wait_time')
        )
        
        dashboard_data.append({
            'stall': stall,
            'peak_hours': peak_hours,
            'current_wait': stall.get_estimated_wait_time(),
            'queue_length': stall.get_current_queue_length(),
            'today_orders': today_demand['total_orders'] or 0,
        })
    
    # Format peak hours for display
    def format_hour(h):
        if h == 0:
            return '12 AM'
        elif h < 12:
            return f'{h} AM'
        elif h == 12:
            return '12 PM'
        else:
            return f'{h-12} PM'
    
    context = {
        'dashboard_data': dashboard_data,
        'format_hour': format_hour,
    }
    return render(request, 'orders/demand_dashboard.html', context)


def api_demand_data(request, stall_id):
    """API endpoint for real-time demand data"""
    stall = get_object_or_404(FoodStall, id=stall_id)
    
    # Get last 7 days of hourly data
    start_date = timezone.now().date() - timedelta(days=7)
    demand_data = DemandTracking.objects.filter(
        stall=stall,
        date__gte=start_date
    ).values('hour').annotate(
        avg_orders=Avg('order_count'),
        total_orders=Sum('order_count')
    ).order_by('hour')
    
    return JsonResponse({
        'stall_name': stall.name,
        'current_wait': stall.get_estimated_wait_time(),
        'queue_length': stall.get_current_queue_length(),
        'peak_hours': DemandTracking.get_peak_hours(stall),
        'hourly_data': list(demand_data)
    })


# ============== User Profile Views ==============

@login_required
def profile_view(request):
    """User profile view"""
    user = request.user
    recent_orders = Order.objects.filter(user=user)[:5]
    
    # Calculate user stats
    total_orders = Order.objects.filter(user=user).count()
    total_spent = Order.objects.filter(
        user=user, status='completed'
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    context = {
        'user': user,
        'recent_orders': recent_orders,
        'total_orders': total_orders,
        'total_spent': total_spent,
    }
    return render(request, 'orders/profile.html', context)


@login_required
def update_profile(request):
    """Update user profile"""
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.email = request.POST.get('email', '')
        user.phone_number = request.POST.get('phone_number', '')
        user.save()
        messages.success(request, 'Profile updated successfully!')
    
    return redirect('profile')
