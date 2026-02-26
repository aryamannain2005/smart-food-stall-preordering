from django.urls import path
from . import views

urlpatterns = [
    # Home
    path('', views.home_view, name='home'),
    
    # Authentication
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Stalls and Menu
    path('stalls/', views.stall_list_view, name='stall_list'),
    path('stalls/<int:stall_id>/', views.stall_detail_view, name='stall_detail'),
    path('menu/', views.menu_view, name='menu'),
    
    # Cart
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:item_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:item_id>/', views.update_cart, name='update_cart'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    
    # Orders
    path('checkout/', views.checkout_view, name='checkout'),
    path('orders/', views.order_history_view, name='order_history'),
    path('orders/<int:order_id>/', views.order_detail_view, name='order_detail'),
    path('orders/<int:order_id>/track/', views.order_tracking_view, name='order_tracking'),
    path('orders/<int:order_id>/cancel/', views.cancel_order, name='cancel_order'),
    
    # Demand Tracking
    path('demand/', views.demand_dashboard_view, name='demand_dashboard'),
    path('api/demand/<int:stall_id>/', views.api_demand_data, name='api_demand_data'),
    
    # Profile
    path('profile/', views.profile_view, name='profile'),
    path('profile/update/', views.update_profile, name='update_profile'),
    
    # Vendor Routes
    path('vendor/dashboard/', views.vendor_dashboard, name='vendor_dashboard'),
    path('vendor/orders/', views.vendor_orders, name='vendor_orders'),
    path('vendor/orders/<int:order_id>/update/', views.vendor_update_order_status, name='vendor_update_order_status'),
    path('vendor/menu/', views.vendor_menu, name='vendor_menu'),
    path('vendor/menu/add/', views.vendor_add_menu_item, name='vendor_add_menu_item'),
    path('vendor/menu/<int:item_id>/edit/', views.vendor_edit_menu_item, name='vendor_edit_menu_item'),
    path('vendor/menu/<int:item_id>/delete/', views.vendor_delete_menu_item, name='vendor_delete_menu_item'),
    path('vendor/stall/create/', views.vendor_create_stall, name='vendor_create_stall'),
    path('vendor/stall/settings/', views.vendor_stall_settings, name='vendor_stall_settings'),
    
    # Search
    path('search/', views.search_view, name='search'),
    
    # Favorites
    path('favorites/', views.favorites_view, name='favorites'),
    path('favorites/toggle/<int:item_id>/', views.toggle_favorite, name='toggle_favorite'),
    
    # Reviews
    path('orders/<int:order_id>/review/', views.add_review, name='add_review'),
    path('stalls/<int:stall_id>/reviews/', views.stall_reviews, name='stall_reviews'),
    
    # Notifications
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/read-all/', views.mark_all_notifications_read, name='mark_all_notifications_read'),
    path('api/notifications/unread-count/', views.get_unread_notifications_count, name='get_unread_notifications_count'),
    
    # Payment
    path('orders/<int:order_id>/payment/', views.payment_view, name='payment'),
    path('payment/history/', views.payment_history, name='payment_history'),
]
