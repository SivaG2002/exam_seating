from django.core.management.base import BaseCommand
from seating_app.models import Teacher

class Command(BaseCommand):
    help = 'Populate demo teacher data into the database'

    def handle(self, *args, **options):
        teachers_data = [
            # CS Department
            ('Dr. Priya Singh', 'Data Structures', 'CS', 'priya.singh@college.edu', '9876543210'),
            ('Prof. Rajesh Kumar', 'Database Systems', 'CS', 'rajesh.kumar@college.edu', '9876543211'),
            ('Dr. Ananya Sharma', 'Web Development', 'CS', 'ananya.sharma@college.edu', '9876543212'),
            ('Prof. Arjun Patel', 'Machine Learning', 'CS', 'arjun.patel@college.edu', '9876543213'),
            ('Dr. Neha Gupta', 'Cloud Computing', 'CS', 'neha.gupta@college.edu', '9876543214'),
            
            # Mechanical Department
            ('Prof. Vikram Singh', 'Thermodynamics', 'MECH', 'vikram.singh@college.edu', '9876543215'),
            ('Dr. Rohan Desai', 'Fluid Mechanics', 'MECH', 'rohan.desai@college.edu', '9876543216'),
            ('Prof. Sneha Nair', 'Machine Design', 'MECH', 'sneha.nair@college.edu', '9876543217'),
            ('Dr. Aditya Verma', 'Automotive Engineering', 'MECH', 'aditya.verma@college.edu', '9876543218'),
            ('Prof. Kavya Iyer', 'Manufacturing Processes', 'MECH', 'kavya.iyer@college.edu', '9876543219'),
            
            # Civil Department
            ('Dr. Amit Joshi', 'Structural Analysis', 'CIVIL', 'amit.joshi@college.edu', '9876543220'),
            ('Prof. Deepa Reddy', 'Concrete Technology', 'CIVIL', 'deepa.reddy@college.edu', '9876543221'),
            ('Dr. Ravi Kumar', 'Geotechnical Engineering', 'CIVIL', 'ravi.kumar@college.edu', '9876543222'),
            ('Prof. Priya Sharma', 'Transportation Engineering', 'CIVIL', 'priya.sharma@college.edu', '9876543223'),
            ('Dr. Suresh Kapoor', 'Water Resources', 'CIVIL', 'suresh.kapoor@college.edu', '9876543224'),
            
            # AI Department
            ('Dr. Aditi Srivastava', 'Deep Learning', 'AI', 'aditi.srivastava@college.edu', '9876543225'),
            ('Prof. Manish Saxena', 'Natural Language Processing', 'AI', 'manish.saxena@college.edu', '9876543226'),
            ('Dr. Ritika Kapoor', 'Computer Vision', 'AI', 'ritika.kapoor@college.edu', '9876543227'),
            ('Prof. Sandeep Chopra', 'Reinforcement Learning', 'AI', 'sandeep.chopra@college.edu', '9876543228'),
            ('Dr. Isha Malhotra', 'Robotics', 'AI', 'isha.malhotra@college.edu', '9876543229'),
        ]

        for name, subject, department, email, phone in teachers_data:
            teacher, created = Teacher.objects.get_or_create(
                name=name,
                defaults={
                    'subject': subject,
                    'department': department,
                    'email': email,
                    'phone': phone,
                }
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Created teacher: {name} ({department})')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'- Teacher already exists: {name}')
                )

        self.stdout.write(self.style.SUCCESS('\nTeacher population complete!'))
        total_count = Teacher.objects.count()
        self.stdout.write(self.style.SUCCESS(f'Total teachers in database: {total_count}'))
