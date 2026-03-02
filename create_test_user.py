import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'exam_seating.settings')
django.setup()

from django.contrib.auth.models import User

# Delete existing test user if it exists
User.objects.filter(username='testuser').delete()

# Create new test user
user = User.objects.create_user(
    username='testuser',
    email='test@gmail.com',
    password='Test@1234'
)

print(f"✓ Test user created successfully!")
print(f"Username: testuser")
print(f"Password: Test@1234")
print(f"Email: test@gmail.com")
