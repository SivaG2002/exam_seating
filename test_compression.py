import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'exam_seating.settings')
django.setup()

from seating_app.allocation_views import compress_allocation_summary

# Test data: simulating allocation entries
test_allocation = [
    {'year': 1, 'dept': 'ai', 'roll_no': 1, 'class_name': 'Room 101'},
    {'year': 1, 'dept': 'ai', 'roll_no': 2, 'class_name': 'Room 101'},
    {'year': 1, 'dept': 'ai', 'roll_no': 3, 'class_name': 'Room 101'},
    {'year': 1, 'dept': 'ai', 'roll_no': 4, 'class_name': 'Room 101'},
    {'year': 1, 'dept': 'ai', 'roll_no': 5, 'class_name': 'Room 101'},
    {'year': 1, 'dept': 'ai', 'roll_no': 6, 'class_name': 'Room 101'},
    {'year': 1, 'dept': 'ai', 'roll_no': 13, 'class_name': 'Room 303'},
    {'year': 1, 'dept': 'ai', 'roll_no': 14, 'class_name': 'Room 303'},
    {'year': 1, 'dept': 'ai', 'roll_no': 15, 'class_name': 'Room 303'},
    {'year': 1, 'dept': 'civil', 'roll_no': 1, 'class_name': 'Room 101'},
    {'year': 1, 'dept': 'civil', 'roll_no': 2, 'class_name': 'Room 101'},
    {'year': 1, 'dept': 'civil', 'roll_no': 3, 'class_name': 'Room 101'},
]

print(f"Input: {len(test_allocation)} allocation entries")
for entry in test_allocation[:5]:
    print(f"  {entry}")
print("  ...")

compressed = compress_allocation_summary(test_allocation)
print(f"\nCompressed: {len(compressed)} entries")
for entry in compressed:
    print(f"  Y{entry['year']} {entry['dept'].upper():8} Roll: {entry['roll_range']:15} in {entry['class_name']}")
