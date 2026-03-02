from django.core.management.base import BaseCommand
from seating_app.models import ClassRoom


class Command(BaseCommand):
    help = 'Populate demo ClassRoom records (20 classrooms with varying capacities)'

    def handle(self, *args, **options):
        classrooms = []
        # Define 20 classrooms with different capacities
        classroom_data = [
            ('Room 101', 30),
            ('Room 102', 40),
            ('Room 103', 35),
            ('Room 104', 50),
            ('Room 105', 45),
            ('Room 201', 60),
            ('Room 202', 55),
            ('Room 203', 40),
            ('Room 204', 35),
            ('Room 205', 50),
            ('Room 301', 45),
            ('Room 302', 60),
            ('Room 303', 50),
            ('Room 304', 40),
            ('Room 305', 55),
            ('Lab 1', 25),
            ('Lab 2', 30),
            ('Seminar Hall 1', 100),
            ('Seminar Hall 2', 80),
            ('Auditorium', 150),
        ]

        for name, capacity in classroom_data:
            classrooms.append(ClassRoom(
                name=name,
                capacity=capacity,
                num_students=0,
            ))

        ClassRoom.objects.bulk_create(classrooms, batch_size=100)
        self.stdout.write(self.style.SUCCESS(f'Inserted 20 demo classrooms'))
