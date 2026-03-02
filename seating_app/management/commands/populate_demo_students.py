from django.core.management.base import BaseCommand
from django.db.models import Max
from seating_app.models import Student
import random
import datetime


class Command(BaseCommand):
    help = 'Populate demo Student records for testing'

    def add_arguments(self, parser):
        parser.add_argument('--count', type=int, default=1000, help='Number of students to create')

    def handle(self, *args, **options):
        count = options.get('count', 1000)
        departments = ['CS', 'MECH', 'CIVIL', 'AI']
        subjects = ['Mathematics', 'Physics', 'Chemistry', 'Programming', 'Electronics', 'Mechanics']
        electives = ['AI Fundamentals', 'Web Development', 'Data Structures', 'Thermodynamics', 'Fluid Mechanics']

        max_roll = Student.objects.aggregate(Max('roll_number'))['roll_number__max'] or 0
        start_roll = max_roll + 1

        students = []
        today = datetime.date.today()
        for i in range(count):
            roll = start_roll + i
            name = f"Student {roll}"
            dept = random.choice(departments)
            year = random.randint(1, 4)
            subject = random.choice(subjects)
            admission = f"ADM{roll:07d}"
            class_roll = str((roll % 60) + 1)
            sem = (year - 1) * 2 + 1
            elective = random.choice(electives)
            # DOB approx 17-22 years old
            age_days = random.randint(17 * 365, 22 * 365)
            dob = today - datetime.timedelta(days=age_days)
            other = f"Demo student ({dept} Year {year})"

            students.append(Student(
                roll_number=roll,
                name=name,
                subject=subject,
                department=dept,
                year=year,
                admission_number=admission,
                class_roll_number=class_roll,
                sem=sem,
                elective_chosen=elective,
                dob=dob,
                other_details=other,
            ))

        Student.objects.bulk_create(students, batch_size=500)
        self.stdout.write(self.style.SUCCESS(f'Inserted {count} demo students'))
