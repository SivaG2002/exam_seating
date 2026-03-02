"""
Management command to generate test student data.
"""
from django.core.management.base import BaseCommand
from seating_app.models import Student


class Command(BaseCommand):
    help = 'Clear all students and generate test data'

    def handle(self, *args, **options):
        # Clear all existing students
        Student.objects.all().delete()
        self.stdout.write(self.style.SUCCESS('Cleared all existing students'))

        # Define student groups: (year, department, count)
        groups = [
            (1, 'AI', 30),
            (2, 'AI', 30),
            (3, 'AI', 30),
            (1, 'CSI', 30),
            (2, 'CS', 30),
            (3, 'CS', 30),
            (1, 'MECH', 30),
            (2, 'MECH', 30),
            (3, 'MECH', 30),
            (1, 'CIVIL', 30),
            (2, 'CIVIL', 30),
            (3, 'CIVIL', 30),
        ]

        students_created = 0
        
        for year, dept, count in groups:
            for roll_no in range(1, count + 1):
                student = Student.objects.create(
                    roll_number=roll_no,
                    name=f"{dept}_{year}_{roll_no}",
                    subject='',
                    department=dept,
                    year=year,
                    admission_number=f"ADM{dept}{year}{roll_no:03d}",
                    class_roll_number=str(roll_no),
                    sem=year,
                    elective_chosen='',
                    other_details=''
                )
                students_created += 1
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\nSuccessfully created {students_created} students:\n'
                f'  AI: 90 students (30 each year 1-3)\n'
                f'  CSI: 30 students (year 1)\n'
                f'  CS: 60 students (30 each year 2-3)\n'
                f'  MECH: 90 students (30 each year 1-3)\n'
                f'  CIVIL: 90 students (30 each year 1-3)\n'
                f'  Total: {students_created} students'
            )
        )
