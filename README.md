# Smart Food Stall Pre-Ordering System

A comprehensive Django-based web and mobile-ready application for smart food stall pre-ordering. This system enables students and users to pre-order food, select preferred time slots, and experience reduced crowd congestion at food stalls.

## Features

### User Features
- **User Registration & Authentication**: Secure signup and login system
- **Food Stall Browsing**: View all available food stalls with real-time wait times
- **Menu Selection**: Browse menus with dietary filters (vegetarian, vegan, gluten-free)
- **Cart Management**: Add, update, and remove items from cart
- **Time Slot Selection**: Choose preferred pickup time slots
- **Order Tracking**: Real-time order status updates
- **Order History**: View past orders and reorder favorites

### System Features
- **Real-time Demand Tracking**: Monitor food demand across all stalls
- **Peak Hours Display**: Show peak order times to users and administrators
- **Queue Management**: Optimize order flow to minimize waiting times
- **Wait Time Estimation**: Calculate and display estimated wait times
- **Admin Dashboard**: Comprehensive admin panel for stall management

### Technical Features
- **Responsive Design**: Works on both web and mobile browsers
- **Bootstrap 5 UI**: Modern, clean user interface
- **Django Admin**: Full-featured admin panel
- **SQLite Database**: Easy setup for development
- **RESTful Architecture**: Ready for API integration

## Technology Stack

- **Backend**: Django 4.x (Python)
- **Frontend**: HTML5, CSS3, Bootstrap 5, JavaScript
- **Database**: SQLite (development) / PostgreSQL (production)
- **Authentication**: Django's built-in authentication system

## Project Structure

```
smart_food_stall/
├── food_stall_system/          # Main Django project
│   ├── settings.py             # Project settings
│   ├── urls.py                 # Main URL configuration
│   └── wsgi.py                 # WSGI configuration
├── orders/                     # Main application
│   ├── models.py               # Database models
│   ├── views.py                # View functions
│   ├── urls.py                 # App URL configuration
│   ├── forms.py                # Form definitions
│   ├── admin.py                # Admin configuration
│   └── templates/              # HTML templates
├── templates/                  # Global templates
│   └── orders/                 # Order app templates
├── static/                     # Static files (CSS, JS, images)
├── media/                      # User uploaded files
├── manage.py                   # Django management script
└── README.md                   # This file
```

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)
- Virtual environment (recommended)

### Step 1: Clone the Repository
```bash
git clone <repository-url>
cd smart_food_stall
```

### Step 2: Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 3: Install Dependencies
```bash
pip install django
```

### Step 4: Run Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### Step 5: Create Superuser (Admin)
```bash
python manage.py createsuperuser
```

### Step 6: Run Development Server
```bash
python manage.py runserver
```

### Step 7: Access the Application
- **Main Site**: http://127.0.0.1:8000/
- **Admin Panel**: http://127.0.0.1:8000/admin/

## Models Overview

### User
Extended Django User model with additional fields:
- Phone number
- Stall owner flag
- Preferred stall

### FoodStall
- Name, description, location
- Owner (User)
- Operating hours
- Queue management (current queue size, average prep time)

### MenuItem
- Name, description, price
- Category association
- Dietary flags (vegetarian, vegan, gluten-free)
- Availability status
- Preparation time

### Order
- User and stall association
- Status tracking (pending, confirmed, preparing, ready, completed, cancelled)
- Payment status
- Time slot selection
- Total amount calculation

### TimeSlot
- Stall association
- Date and time range
- Maximum orders capacity
- Current orders count
- Availability status

### DemandTracking
- Hourly demand data per stall
- Order count and revenue tracking
- Peak indicator calculation
- Historical data for analytics

## Key Functionalities

### 1. User Registration
- Custom registration form with phone number
- Email validation
- Automatic login after registration

### 2. Food Selection
- Browse stalls with wait time indicators
- Filter menu items by dietary preferences
- View item details and preparation time

### 3. Order Tracking
- Real-time status updates
- Estimated ready time
- Order history with details

### 4. Demand Dashboard
- Real-time demand visualization
- Peak hours identification
- Stall-wise analytics

### 5. Queue Optimization
- Smart time slot suggestions
- Wait time estimation
- Load balancing across time slots

## API Endpoints (Views)

| URL | View | Description |
|-----|------|-------------|
| `/` | home | Landing page |
| `/register/` | register | User registration |
| `/login/` | user_login | User login |
| `/logout/` | user_logout | User logout |
| `/stalls/` | stall_list | List all food stalls |
| `/stalls/<id>/` | stall_detail | Stall details with menu |
| `/menu/` | menu | Browse all menu items |
| `/cart/` | cart_view | View cart |
| `/cart/add/<id>/` | add_to_cart | Add item to cart |
| `/cart/update/<id>/` | update_cart | Update cart item |
| `/cart/remove/<id>/` | remove_from_cart | Remove from cart |
| `/checkout/` | checkout | Checkout process |
| `/orders/` | order_history | Order history |
| `/orders/<id>/` | order_detail | Order details |
| `/orders/<id>/track/` | order_tracking | Track order status |
| `/orders/<id>/cancel/` | cancel_order | Cancel order |
| `/demand/` | demand_dashboard | Demand analytics |
| `/profile/` | profile | User profile |

## Admin Features

- **User Management**: View and manage all users
- **Stall Management**: Add, edit, delete food stalls
- **Menu Management**: Manage menu items and categories
- **Order Management**: View and update order statuses
- **Time Slot Management**: Configure available time slots
- **Demand Analytics**: View demand tracking data

## Future Enhancements

1. **Mobile App**: Native iOS/Android apps using Django REST Framework
2. **Payment Integration**: Online payment gateway integration
3. **Push Notifications**: Real-time order status notifications
4. **AI Recommendations**: Personalized food recommendations
5. **Loyalty Program**: Points and rewards system
6. **Multi-language Support**: Internationalization

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is developed for educational purposes as part of the LPU assignment.

## Contact

For any queries or support, please contact the development team.

---

**Developed with ❤️ using Django**
