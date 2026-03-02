import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'exam_seating.settings')
django.setup()

from seating_app.models import Student
from collections import Counter

total = Student.objects.count()
print(f"Total students in DB: {total}")

depts = Counter(s.department for s in Student.objects.all())
print(f"\nPer department:")
for dept, count in sorted(depts.items()):
    print(f"  {dept}: {count}")

# Check for duplicates
roll_counts = Counter((s.year, s.department, s.class_roll_number) for s in Student.objects.all())
duplicates = {k: v for k, v in roll_counts.items() if v > 1}
if duplicates:
    print(f"\nDuplicate students found:")
    for (year, dept, roll), count in duplicates.items():
        print(f"  Year {year}, {dept}, Roll {roll}: {count} times")
else:
    print(f"\nNo duplicates found")
