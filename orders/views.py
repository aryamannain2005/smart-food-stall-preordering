from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Count, Avg, Sum, Q
from django.db import models
from datetime import timedelta, datetime
import json

from .models import (
    User, FoodStall, MenuItem, Category, Order, OrderItem,
    TimeSlot, DemandTracking, Cart, CartItem, Favorite, Review,
    Notification, Payment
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


# ============== Vendor Views ==============

@login_required
def vendor_dashboard(request):
    """Vendor dashboard view"""
    if not request.user.is_stall_owner:
        messages.error(request, 'Access denied. Vendor account required.')
        return redirect('home')
    
    try:
        stall = FoodStall.objects.get(owner=request.user)
    except FoodStall.DoesNotExist:
        messages.info(request, 'Please create your food stall first.')
        return redirect('vendor_create_stall')
    
    # Get today's orders
    today = timezone.now().date()
    today_orders = Order.objects.filter(
        stall=stall,
        created_at__date=today
    )
    
    # Calculate statistics
    stats = {
        'total_orders_today': today_orders.count(),
        'pending_orders': today_orders.filter(status='pending').count(),
        'preparing_orders': today_orders.filter(status='preparing').count(),
        'ready_orders': today_orders.filter(status='ready').count(),
        'completed_orders': today_orders.filter(status='completed').count(),
        'today_revenue': today_orders.filter(payment_status='paid').aggregate(Sum('total_amount'))['total_amount__sum'] or 0,
        'total_menu_items': MenuItem.objects.filter(stall=stall).count(),
        'active_menu_items': MenuItem.objects.filter(stall=stall, is_available=True).count(),
    }
    
    # Get recent orders
    recent_orders = today_orders.order_by('-created_at')[:10]
    
    # Get popular items
    popular_items = MenuItem.objects.filter(
        stall=stall,
        orderitem__order__created_at__gte=timezone.now() - timedelta(days=7)
    ).annotate(
        order_count=Count('orderitem')
    ).order_by('-order_count')[:5]
    
    context = {
        'stall': stall,
        'stats': stats,
        'recent_orders': recent_orders,
        'popular_items': popular_items,
    }
    
    return render(request, 'orders/vendor/dashboard.html', context)


@login_required
def vendor_orders(request):
    """Vendor orders management view"""
    if not request.user.is_stall_owner:
        messages.error(request, 'Access denied. Vendor account required.')
        return redirect('home')
    
    try:
        stall = FoodStall.objects.get(owner=request.user)
    except FoodStall.DoesNotExist:
        messages.error(request, 'Please create your food stall first.')
        return redirect('vendor_create_stall')
    
    # Filter orders
    status_filter = request.GET.get('status', 'all')
    orders = Order.objects.filter(stall=stall).order_by('-created_at')
    
    if status_filter != 'all':
        orders = orders.filter(status=status_filter)
    
    context = {
        'stall': stall,
        'orders': orders,
        'status_filter': status_filter,
    }
    
    return render(request, 'orders/vendor/orders.html', context)


@login_required
def vendor_update_order_status(request, order_id):
    """Update order status"""
    if not request.user.is_stall_owner:
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        stall = FoodStall.objects.get(owner=request.user)
        order = get_object_or_404(Order, id=order_id, stall=stall)
        
        if request.method == 'POST':
            new_status = request.POST.get('status')
            if new_status in dict(Order.STATUS_CHOICES).keys():
                order.status = new_status
                order.save()
                messages.success(request, f'Order #{order.id} status updated to {new_status}.')
                return JsonResponse({'success': True, 'status': new_status})
            else:
                return JsonResponse({'error': 'Invalid status'}, status=400)
    except FoodStall.DoesNotExist:
        return JsonResponse({'error': 'Stall not found'}, status=404)
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


@login_required
def vendor_menu(request):
    """Vendor menu management view"""
    if not request.user.is_stall_owner:
        messages.error(request, 'Access denied. Vendor account required.')
        return redirect('home')
    
    try:
        stall = FoodStall.objects.get(owner=request.user)
    except FoodStall.DoesNotExist:
        messages.error(request, 'Please create your food stall first.')
        return redirect('vendor_create_stall')
    
    menu_items = MenuItem.objects.filter(stall=stall).order_by('category', 'name')
    categories = Category.objects.all()
    
    context = {
        'stall': stall,
        'menu_items': menu_items,
        'categories': categories,
    }
    
    return render(request, 'orders/vendor/menu.html', context)


@login_required
def vendor_add_menu_item(request):
    """Add new menu item"""
    if not request.user.is_stall_owner:
        messages.error(request, 'Access denied. Vendor account required.')
        return redirect('home')
    
    try:
        stall = FoodStall.objects.get(owner=request.user)
    except FoodStall.DoesNotExist:
        messages.error(request, 'Please create your food stall first.')
        return redirect('vendor_create_stall')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        price = request.POST.get('price')
        category_id = request.POST.get('category')
        prep_time = request.POST.get('prep_time', 10)
        is_vegetarian = request.POST.get('is_vegetarian') == 'on'
        is_vegan = request.POST.get('is_vegan') == 'on'
        is_gluten_free = request.POST.get('is_gluten_free') == 'on'
        is_available = request.POST.get('is_available') == 'on'
        
        category = get_object_or_404(Category, id=category_id)
        
        MenuItem.objects.create(
            stall=stall,
            name=name,
            description=description,
            price=price,
            category=category,
            preparation_time=prep_time,
            is_vegetarian=is_vegetarian,
            is_vegan=is_vegan,
            is_gluten_free=is_gluten_free,
            is_available=is_available
        )
        
        messages.success(request, f'{name} added to menu successfully!')
        return redirect('vendor_menu')
    
    categories = Category.objects.all()
    context = {
        'stall': stall,
        'categories': categories,
    }
    
    return render(request, 'orders/vendor/add_menu_item.html', context)


@login_required
def vendor_edit_menu_item(request, item_id):
    """Edit menu item"""
    if not request.user.is_stall_owner:
        messages.error(request, 'Access denied. Vendor account required.')
        return redirect('home')
    
    try:
        stall = FoodStall.objects.get(owner=request.user)
        item = get_object_or_404(MenuItem, id=item_id, stall=stall)
    except FoodStall.DoesNotExist:
        messages.error(request, 'Stall not found.')
        return redirect('home')
    
    if request.method == 'POST':
        item.name = request.POST.get('name')
        item.description = request.POST.get('description')
        item.price = request.POST.get('price')
        item.category = get_object_or_404(Category, id=request.POST.get('category'))
        item.preparation_time = request.POST.get('prep_time', 10)
        item.is_vegetarian = request.POST.get('is_vegetarian') == 'on'
        item.is_vegan = request.POST.get('is_vegan') == 'on'
        item.is_gluten_free = request.POST.get('is_gluten_free') == 'on'
        item.is_available = request.POST.get('is_available') == 'on'
        item.save()
        
        messages.success(request, f'{item.name} updated successfully!')
        return redirect('vendor_menu')
    
    categories = Category.objects.all()
    context = {
        'stall': stall,
        'item': item,
        'categories': categories,
    }
    
    return render(request, 'orders/vendor/edit_menu_item.html', context)


@login_required
def vendor_delete_menu_item(request, item_id):
    """Delete menu item"""
    if not request.user.is_stall_owner:
        messages.error(request, 'Access denied. Vendor account required.')
        return redirect('home')
    
    try:
        stall = FoodStall.objects.get(owner=request.user)
        item = get_object_or_404(MenuItem, id=item_id, stall=stall)
        item_name = item.name
        item.delete()
        messages.success(request, f'{item_name} deleted successfully!')
    except FoodStall.DoesNotExist:
        messages.error(request, 'Stall not found.')
    
    return redirect('vendor_menu')


@login_required
def vendor_create_stall(request):
    """Create food stall"""
    if not request.user.is_stall_owner:
        messages.error(request, 'Access denied. Vendor account required.')
        return redirect('home')
    
    # Check if user already has a stall
    if FoodStall.objects.filter(owner=request.user).exists():
        messages.info(request, 'You already have a food stall.')
        return redirect('vendor_dashboard')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        location = request.POST.get('location')
        opening_time = request.POST.get('opening_time')
        closing_time = request.POST.get('closing_time')
        
        FoodStall.objects.create(
            owner=request.user,
            name=name,
            description=description,
            location=location,
            opening_time=opening_time,
            closing_time=closing_time,
            is_active=True
        )
        
        messages.success(request, f'{name} created successfully!')
        return redirect('vendor_dashboard')
    
    return render(request, 'orders/vendor/create_stall.html')


@login_required
def vendor_stall_settings(request):
    """Vendor stall settings"""
    if not request.user.is_stall_owner:
        messages.error(request, 'Access denied. Vendor account required.')
        return redirect('home')
    
    try:
        stall = FoodStall.objects.get(owner=request.user)
    except FoodStall.DoesNotExist:
        messages.error(request, 'Please create your food stall first.')
        return redirect('vendor_create_stall')
    
    if request.method == 'POST':
        stall.name = request.POST.get('name')
        stall.description = request.POST.get('description')
        stall.location = request.POST.get('location')
        stall.opening_time = request.POST.get('opening_time')
        stall.closing_time = request.POST.get('closing_time')
        stall.is_active = request.POST.get('is_active') == 'on'
        stall.save()
        
        messages.success(request, 'Stall settings updated successfully!')
        return redirect('vendor_stall_settings')
    
    context = {
        'stall': stall,
    }
    
    return render(request, 'orders/vendor/stall_settings.html', context)


# ============== Search & Filter Views ==============

def search_view(request):
    """Search for menu items and stalls"""
    query = request.GET.get('q', '')
    category_filter = request.GET.get('category', '')
    stall_filter = request.GET.get('stall', '')
    dietary_filter = request.GET.get('dietary', '')
    
    menu_items = MenuItem.objects.filter(is_available=True)
    stalls = FoodStall.objects.filter(is_active=True)
    
    if query:
        menu_items = menu_items.filter(
            models.Q(name__icontains=query) |
            models.Q(description__icontains=query)
        )
        stalls = stalls.filter(
            models.Q(name__icontains=query) |
            models.Q(description__icontains=query)
        )
    
    if category_filter:
        menu_items = menu_items.filter(category_id=category_filter)
    
    if stall_filter:
        menu_items = menu_items.filter(stall_id=stall_filter)
    
    if dietary_filter == 'vegetarian':
        menu_items = menu_items.filter(is_vegetarian=True)
    elif dietary_filter == 'vegan':
        menu_items = menu_items.filter(is_vegan=True)
    elif dietary_filter == 'gluten_free':
        menu_items = menu_items.filter(is_gluten_free=True)
    
    categories = Category.objects.all()
    all_stalls = FoodStall.objects.filter(is_active=True)
    
    context = {
        'query': query,
        'menu_items': menu_items,
        'stalls': stalls,
        'categories': categories,
        'all_stalls': all_stalls,
        'selected_category': category_filter,
        'selected_stall': stall_filter,
        'selected_dietary': dietary_filter,
    }
    
    return render(request, 'orders/search.html', context)


# ============== Favorites Views ==============

@login_required
def favorites_view(request):
    """View user's favorite items"""
    favorites = Favorite.objects.filter(user=request.user).select_related('menu_item', 'menu_item__stall')
    
    context = {
        'favorites': favorites,
    }
    
    return render(request, 'orders/favorites.html', context)


@login_required
def toggle_favorite(request, item_id):
    """Add or remove item from favorites"""
    menu_item = get_object_or_404(MenuItem, id=item_id)
    
    favorite, created = Favorite.objects.get_or_create(
        user=request.user,
        menu_item=menu_item
    )
    
    if not created:
        favorite.delete()
        return JsonResponse({'status': 'removed', 'message': 'Removed from favorites'})
    
    return JsonResponse({'status': 'added', 'message': 'Added to favorites'})


# ============== Review Views ==============

@login_required
def add_review(request, order_id):
    """Add review for completed order"""
    order = get_object_or_404(Order, id=order_id, user=request.user, status='completed')
    
    if hasattr(order, 'review'):
        messages.warning(request, 'You have already reviewed this order.')
        return redirect('order_detail', order_id=order_id)
    
    if request.method == 'POST':
        rating = int(request.POST.get('rating', 3))
        food_quality = int(request.POST.get('food_quality', 3))
        service_quality = int(request.POST.get('service_quality', 3))
        comment = request.POST.get('comment', '')
        
        Review.objects.create(
            order=order,
            user=request.user,
            stall=order.stall,
            rating=rating,
            food_quality=food_quality,
            service_quality=service_quality,
            comment=comment
        )
        
        messages.success(request, 'Thank you for your review!')
        return redirect('order_detail', order_id=order_id)
    
    context = {
        'order': order,
    }
    
    return render(request, 'orders/add_review.html', context)


def stall_reviews(request, stall_id):
    """View all reviews for a stall"""
    stall = get_object_or_404(FoodStall, id=stall_id)
    reviews = Review.objects.filter(stall=stall).select_related('user').order_by('-created_at')
    
    # Calculate average ratings
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0
    avg_food = reviews.aggregate(Avg('food_quality'))['food_quality__avg'] or 0
    avg_service = reviews.aggregate(Avg('service_quality'))['service_quality__avg'] or 0
    
    context = {
        'stall': stall,
        'reviews': reviews,
        'avg_rating': round(avg_rating, 1),
        'avg_food': round(avg_food, 1),
        'avg_service': round(avg_service, 1),
        'total_reviews': reviews.count(),
    }
    
    return render(request, 'orders/stall_reviews.html', context)


# ============== Notification Views ==============

@login_required
def notifications_view(request):
    """View all notifications"""
    notifications = Notification.objects.filter(user=request.user)
    unread_count = notifications.filter(is_read=False).count()
    
    context = {
        'notifications': notifications,
        'unread_count': unread_count,
    }
    
    return render(request, 'orders/notifications.html', context)


@login_required
def mark_notification_read(request, notification_id):
    """Mark notification as read"""
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.save()
    
    return JsonResponse({'status': 'success'})


@login_required
def mark_all_notifications_read(request):
    """Mark all notifications as read"""
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    
    return JsonResponse({'status': 'success'})


@login_required
def get_unread_notifications_count(request):
    """Get count of unread notifications"""
    count = Notification.objects.filter(user=request.user, is_read=False).count()
    return JsonResponse({'count': count})


# ============== Payment Views ==============

@login_required
def payment_view(request, order_id):
    """Payment page for order"""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    if hasattr(order, 'payment'):
        payment = order.payment
    else:
        payment = Payment.objects.create(
            order=order,
            amount=order.total_amount,
            status='pending'
        )
    
    if request.method == 'POST':
        payment_method = request.POST.get('payment_method', 'cash')
        payment.payment_method = payment_method
        
        if payment_method == 'cash':
            payment.status = 'completed'
            payment.payment_date = timezone.now()
            order.payment_status = 'paid'
            order.save()
            
            # Create notification
            Notification.objects.create(
                user=request.user,
                notification_type='order_confirmed',
                title='Order Confirmed',
                message=f'Your order #{order.id} has been confirmed and will be ready at {order.pickup_time.strftime("%I:%M %p")}',
                order=order
            )
        else:
            # For other payment methods, simulate payment processing
            import random
            payment.transaction_id = f'TXN{random.randint(100000, 999999)}'
            payment.status = 'completed'
            payment.payment_date = timezone.now()
            order.payment_status = 'paid'
            order.save()
            
            # Create notification
            Notification.objects.create(
                user=request.user,
                notification_type='order_confirmed',
                title='Payment Successful',
                message=f'Payment of ₹{order.total_amount} received. Order #{order.id} confirmed.',
                order=order
            )
        
        payment.save()
        messages.success(request, 'Payment successful! Your order has been confirmed.')
        return redirect('order_detail', order_id=order.id)
    
    context = {
        'order': order,
        'payment': payment,
    }
    
    return render(request, 'orders/payment.html', context)


@login_required
def payment_history(request):
    """View payment history"""
    payments = Payment.objects.filter(order__user=request.user).select_related('order').order_by('-created_at')
    
    context = {
        'payments': payments,
    }
    
    return render(request, 'orders/payment_history.html', context)
