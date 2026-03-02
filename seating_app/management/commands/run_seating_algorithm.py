"""
Management command to run seating allocation algorithm.

Usage:
    python manage.py run_seating_algorithm
"""

import logging
from django.core.management.base import BaseCommand
from django.db.models import F
from seating_app.models import Student, ClassRoom, Teacher
from utils.seating_allocator import generate_seating
from utils.pdf_generator import PDFGenerator

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Run exam seating allocation algorithm'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--allocation-pdf',
            type=str,
            default='allocation_summary.pdf',
            help='Output filename for allocation PDF'
        )
        parser.add_argument(
            '--seating-pdf',
            type=str,
            default='seating_layout.pdf',
            help='Output filename for seating layout PDF'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting seating allocation...'))
        
        try:
            # Fetch students from database
            students_qs = Student.objects.all().values(
                'id',
                'name',
                'department',
                'year',
                'semester',
                'elective_chosen',
                'class_roll_number'
            )
            
            students = [
                {
                    'id': s['id'],
                    'name': s['name'],
                    'dept': s['department'],
                    'year': s['year'],
                    'sem': s['semester'],
                    'elective': s['elective_chosen'],
                    'roll_no': s['class_roll_number']
                }
                for s in students_qs
            ]
            
            # Fetch classrooms from database
            classrooms_qs = ClassRoom.objects.all().values(
                'name',
                'bench_rows',
                'bench_columns'
            )
            
            classrooms = [
                {
                    'class_name': c['name'],
                    'rows': c['bench_rows'],
                    'cols': c['bench_columns']
                }
                for c in classrooms_qs
            ]
            
            self.stdout.write(f"  Students: {len(students)}")
            self.stdout.write(f"  Classrooms: {len(classrooms)}")
            
            # Run allocation
            allocation_summary, seating_matrices = generate_seating(students, classrooms)
            
            self.stdout.write(self.style.SUCCESS(f'✓ Allocation complete'))
            self.stdout.write(f"  Classes filled: {len(seating_matrices)}")
            self.stdout.write(f"  Summary entries: {len(allocation_summary)}")
            
            # Generate PDFs
            pdf_gen = PDFGenerator()
            alloc_pdf = pdf_gen.generate_allocation_pdf(
                allocation_summary,
                options['allocation_pdf']
            )
            seating_pdf = pdf_gen.generate_seating_pdf(
                seating_matrices,
                options['seating_pdf']
            )
            
            self.stdout.write(self.style.SUCCESS(f'✓ PDFs generated'))
            self.stdout.write(f"  {options['allocation_pdf']}")
            self.stdout.write(f"  {options['seating_pdf']}")
            
        except ValueError as e:
            self.stdout.write(self.style.ERROR(f'Error: {str(e)}'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Unexpected error: {str(e)}'))
            logger.exception("Seating allocation failed")
