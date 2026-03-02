"""
Management command to setup optimal seating distribution.
Calculates and stores optimal students_per_bench based on student and classroom counts.
"""
from django.core.management.base import BaseCommand
from seating_app.models import Student, ClassRoom


class Command(BaseCommand):
    help = 'Calculate and setup optimal seating distribution'

    def handle(self, *args, **options):
        # Count total students
        total_students = Student.objects.count()
        
        # Get all classrooms
        classrooms = ClassRoom.objects.all()
        num_classrooms = len(classrooms)
        
        if not classrooms:
            self.stdout.write(self.style.ERROR('No classrooms found!'))
            return
        
        if total_students == 0:
            self.stdout.write(self.style.ERROR('No students found!'))
            return
        
        # Calculate benches per classroom
        classrooms_info = []
        total_benches = 0
        
        for c in classrooms:
            benches = c.bench_rows * c.bench_columns
            classrooms_info.append({
                'id': c.id,
                'name': c.name,
                'benches': benches,
                'rows': c.bench_rows,
                'cols': c.bench_columns
            })
            total_benches += benches
        
        # Calculate students per bench across all classrooms
        # Using formula: students_per_bench = ceil(total_students / total_benches)
        import math
        students_per_bench = math.ceil(total_students / total_benches)
        
        # Ensure at least 1 student per bench
        if students_per_bench < 1:
            students_per_bench = 1
        
        self.stdout.write('\n' + '='*60)
        self.stdout.write('SEATING DISTRIBUTION SETUP')
        self.stdout.write('='*60)
        self.stdout.write(f'\nTotal Students: {total_students}')
        self.stdout.write(f'Total Classrooms: {num_classrooms}')
        self.stdout.write(f'Total Benches: {total_benches}')
        self.stdout.write(f'Recommended Students/Bench: {students_per_bench}')
        self.stdout.write(f'Total Capacity: {total_benches * students_per_bench}\n')
        
        self.stdout.write('Classroom Distribution:')
        self.stdout.write('-'*60)
        
        for info in classrooms_info:
            capacity = info['benches'] * students_per_bench
            self.stdout.write(
                f"  {info['name']:20} | {info['rows']}x{info['cols']}={info['benches']} benches | "
                f"Capacity: {capacity}"
            )
        
        self.stdout.write('-'*60)
        self.stdout.write(
            self.style.SUCCESS(
                f'\nOptimal Configuration:\n'
                f'  Students per Bench: {students_per_bench}\n'
                f'  Use this value for ALL classrooms on the Seating Distribution page'
            )
        )
        self.stdout.write(
            '\nNext Steps:\n'
            '1. Go to the Seating Distribution page in the web app\n'
            f'2. Enter "{students_per_bench}" in each classroom field\n'
            '3. Click Save\n'
            '4. Run the seating allocation algorithm'
        )
        self.stdout.write('='*60 + '\n')
