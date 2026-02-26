from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import datetime, timedelta
from orders.models import User, FoodStall, Category, MenuItem, TimeSlot


class Command(BaseCommand):
    help = 'Populate database with sample data'

    def handle(self, *args, **kwargs):
        self.stdout.write('Populating database with sample data...')
        
        # Create categories
        self.stdout.write('Creating categories...')
        categories_data = [
            {'name': 'Main Course', 'description': 'Hearty main dishes'},
            {'name': 'Snacks', 'description': 'Quick bites and snacks'},
            {'name': 'Beverages', 'description': 'Drinks and refreshments'},
            {'name': 'Desserts', 'description': 'Sweet treats'},
            {'name': 'Breakfast', 'description': 'Morning meals'},
        ]
        
        categories = {}
        for cat_data in categories_data:
            cat, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults={'description': cat_data['description']}
            )
            categories[cat.name] = cat
            if created:
                self.stdout.write(f'  Created category: {cat.name}')
        
        # Create vendor users
        self.stdout.write('Creating vendor users...')
        vendors_data = [
            {'username': 'vendor1', 'email': 'vendor1@example.com', 'first_name': 'John', 'last_name': 'Doe'},
            {'username': 'vendor2', 'email': 'vendor2@example.com', 'first_name': 'Jane', 'last_name': 'Smith'},
            {'username': 'vendor3', 'email': 'vendor3@example.com', 'first_name': 'Mike', 'last_name': 'Johnson'},
        ]
        
        vendors = []
        for vendor_data in vendors_data:
            vendor, created = User.objects.get_or_create(
                username=vendor_data['username'],
                defaults={
                    'email': vendor_data['email'],
                    'first_name': vendor_data['first_name'],
                    'last_name': vendor_data['last_name'],
                    'is_stall_owner': True,
                    'phone_number': '+1234567890'
                }
            )
            if created:
                vendor.set_password('password123')
                vendor.save()
                self.stdout.write(f'  Created vendor: {vendor.username}')
            vendors.append(vendor)
        
        # Create food stalls
        self.stdout.write('Creating food stalls...')
        stalls_data = [
            {
                'name': 'Tasty Bites',
                'description': 'Delicious Indian and Continental cuisine',
                'location': 'Building A, Ground Floor',
                'owner': vendors[0],
            },
            {
                'name': 'Quick Snacks Corner',
                'description': 'Fast food and snacks',
                'location': 'Building B, First Floor',
                'owner': vendors[1],
            },
            {
                'name': 'Healthy Eats',
                'description': 'Nutritious and healthy food options',
                'location': 'Building C, Ground Floor',
                'owner': vendors[2],
            },
        ]
        
        stalls = []
        for stall_data in stalls_data:
            stall, created = FoodStall.objects.get_or_create(
                name=stall_data['name'],
                defaults={
                    'description': stall_data['description'],
                    'location': stall_data['location'],
                    'owner': stall_data['owner'],
                    'opening_time': datetime.strptime('08:00', '%H:%M').time(),
                    'closing_time': datetime.strptime('20:00', '%H:%M').time(),
                    'is_active': True,
                }
            )
            if created:
                self.stdout.write(f'  Created stall: {stall.name}')
            stalls.append(stall)
        
        # Create menu items
        self.stdout.write('Creating menu items...')
        menu_items_data = [
            # Tasty Bites
            {'stall': stalls[0], 'name': 'Chicken Biryani', 'category': 'Main Course', 'price': 12.99, 'prep_time': 15, 'veg': False},
            {'stall': stalls[0], 'name': 'Paneer Tikka', 'category': 'Main Course', 'price': 10.99, 'prep_time': 12, 'veg': True},
            {'stall': stalls[0], 'name': 'Masala Dosa', 'category': 'Breakfast', 'price': 8.99, 'prep_time': 10, 'veg': True},
            {'stall': stalls[0], 'name': 'Mango Lassi', 'category': 'Beverages', 'price': 4.99, 'prep_time': 3, 'veg': True},
            {'stall': stalls[0], 'name': 'Gulab Jamun', 'category': 'Desserts', 'price': 5.99, 'prep_time': 2, 'veg': True},
            
            # Quick Snacks Corner
            {'stall': stalls[1], 'name': 'Burger Combo', 'category': 'Main Course', 'price': 9.99, 'prep_time': 8, 'veg': False},
            {'stall': stalls[1], 'name': 'French Fries', 'category': 'Snacks', 'price': 3.99, 'prep_time': 5, 'veg': True},
            {'stall': stalls[1], 'name': 'Pizza Slice', 'category': 'Snacks', 'price': 5.99, 'prep_time': 7, 'veg': True},
            {'stall': stalls[1], 'name': 'Cold Coffee', 'category': 'Beverages', 'price': 4.49, 'prep_time': 3, 'veg': True},
            {'stall': stalls[1], 'name': 'Chocolate Shake', 'category': 'Beverages', 'price': 5.49, 'prep_time': 3, 'veg': True},
            
            # Healthy Eats
            {'stall': stalls[2], 'name': 'Quinoa Bowl', 'category': 'Main Course', 'price': 11.99, 'prep_time': 10, 'veg': True, 'vegan': True},
            {'stall': stalls[2], 'name': 'Greek Salad', 'category': 'Main Course', 'price': 9.99, 'prep_time': 5, 'veg': True},
            {'stall': stalls[2], 'name': 'Fruit Smoothie', 'category': 'Beverages', 'price': 6.99, 'prep_time': 4, 'veg': True, 'vegan': True},
            {'stall': stalls[2], 'name': 'Protein Bar', 'category': 'Snacks', 'price': 3.49, 'prep_time': 1, 'veg': True},
            {'stall': stalls[2], 'name': 'Oatmeal Bowl', 'category': 'Breakfast', 'price': 7.99, 'prep_time': 5, 'veg': True, 'vegan': True},
        ]
        
        for item_data in menu_items_data:
            item, created = MenuItem.objects.get_or_create(
                stall=item_data['stall'],
                name=item_data['name'],
                defaults={
                    'description': f'Delicious {item_data["name"]}',
                    'category': categories[item_data['category']],
                    'price': item_data['price'],
                    'preparation_time': item_data['prep_time'],
                    'is_vegetarian': item_data.get('veg', False),
                    'is_vegan': item_data.get('vegan', False),
                    'is_available': True,
                }
            )
            if created:
                self.stdout.write(f'  Created menu item: {item.name} at {item.stall.name}')
        
        # Create time slots for today and tomorrow
        self.stdout.write('Creating time slots...')
        today = timezone.now().date()
        for day_offset in range(2):
            date = today + timedelta(days=day_offset)
            for stall in stalls:
                # Create time slots from 9 AM to 7 PM (every hour)
                for hour in range(9, 20):
                    start_time = datetime.strptime(f'{hour:02d}:00', '%H:%M').time()
                    end_time = datetime.strptime(f'{hour+1:02d}:00', '%H:%M').time()
                    
                    slot, created = TimeSlot.objects.get_or_create(
                        stall=stall,
                        date=date,
                        start_time=start_time,
                        end_time=end_time,
                        defaults={
                            'max_orders': 10,
                            'current_orders': 0,
                            'is_available': True,
                        }
                    )
        
        self.stdout.write('Creating regular users...')
        regular_users_data = [
            {'username': 'student1', 'email': 'student1@example.com', 'first_name': 'Alice', 'last_name': 'Brown'},
            {'username': 'student2', 'email': 'student2@example.com', 'first_name': 'Bob', 'last_name': 'Wilson'},
        ]
        
        for user_data in regular_users_data:
            user, created = User.objects.get_or_create(
                username=user_data['username'],
                defaults={
                    'email': user_data['email'],
                    'first_name': user_data['first_name'],
                    'last_name': user_data['last_name'],
                    'is_stall_owner': False,
                    'phone_number': '+1234567890'
                }
            )
            if created:
                user.set_password('password123')
                user.save()
                self.stdout.write(f'  Created user: {user.username}')
        
        self.stdout.write(self.style.SUCCESS('\nDatabase populated successfully!'))
        self.stdout.write('\nLogin credentials:')
        self.stdout.write('  Vendors: vendor1/vendor2/vendor3 (password: password123)')
        self.stdout.write('  Students: student1/student2 (password: password123)')
