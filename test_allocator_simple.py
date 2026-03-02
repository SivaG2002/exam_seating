import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'exam_seating.settings')
django.setup()

from seating_app.models import Student, ClassRoom
from utils.seating_allocator import SeatingAllocator

# Prepare students
students = []
for x in Student.objects.all():
    dept = x.department.split('_')[0].lower() if x.department else ''
    students.append({
        'id': str(x.id),
        'name': x.name,
        'dept': dept,
        'year': x.year,
        'sem': x.sem,
        'roll_no': x.class_roll_number
    })

print(f"Input students: {len(students)}")

# Check for dups
from collections import Counter
keys = [(s['year'], s['dept'], s['roll_no']) for s in students]
dups = Counter(keys)
dup_count = sum(1 for k, v in dups.items() if v > 1)
print(f"Duplicate student keys: {dup_count}")

# Prepare classrooms
classrooms = []
for x in ClassRoom.objects.all():
    classrooms.append({
        'class_name': x.name,
        'rows': x.bench_rows,
        'cols': x.bench_columns,
        'students_per_bench': 1
    })

print(f"Total classrooms: {len(classrooms)}")
print("Starting allocation test...")

try:
    allocator = SeatingAllocator(students, classrooms)
    summary, matrices = allocator.generate_seating()
except Exception as e:
    print(f"ERROR: {e}")
