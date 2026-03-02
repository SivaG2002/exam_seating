"""
Example usage of seating allocation system.

Run standalone:
  python example_seating_allocation.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'exam_seating.settings')
django.setup()

from utils.seating_allocator import generate_seating
from utils.pdf_generator import PDFGenerator
import json


def example_1_basic():
    """Basic allocation example."""
    print("\n" + "="*60)
    print("EXAMPLE 1: Basic Seating Allocation")
    print("="*60)
    
    # Sample data
    students = [
        {'id': '1', 'name': 'Alice Johnson', 'dept': 'CS', 'year': 1, 'sem': 1, 'elective': 'AI', 'roll_no': 1},
        {'id': '2', 'name': 'Bob Smith', 'dept': 'CS', 'year': 1, 'sem': 1, 'elective': 'AI', 'roll_no': 2},
        {'id': '3', 'name': 'Charlie Brown', 'dept': 'CS', 'year': 1, 'sem': 1, 'elective': 'Web', 'roll_no': 3},
        {'id': '4', 'name': 'David Wilson', 'dept': 'MECH', 'year': 1, 'sem': 1, 'elective': 'CAD', 'roll_no': 4},
        {'id': '5', 'name': 'Eve Davis', 'dept': 'MECH', 'year': 1, 'sem': 1, 'elective': 'CAD', 'roll_no': 5},
        {'id': '6', 'name': 'Frank Miller', 'dept': 'CIVIL', 'year': 1, 'sem': 1, 'elective': 'Struct', 'roll_no': 6},
    ]
    
    classrooms = [
        {'class_name': 'Lab A', 'rows': 3, 'cols': 3},
        {'class_name': 'Lab B', 'rows': 2, 'cols': 3},
    ]
    
    # Run allocation
    summary, matrices = generate_seating(students, classrooms)
    
    print(f"\nInput: {len(students)} students, {len(classrooms)} classrooms")
    print(f"Output: {len(summary)} summary entries, {len(matrices)} matrices")
    
    # Display summary
    print("\nAllocation Summary:")
    print("-" * 80)
    print(f"{'Class':<12} {'Dept':<8} {'Year':<6} {'Sem':<6} {'Elective':<10} {'Roll Range':<20}")
    print("-" * 80)
    for entry in summary:
        print(
            f"{entry['class_name']:<12} "
            f"{entry['dept']:<8} "
            f"{entry['year']:<6} "
            f"{entry['sem']:<6} "
            f"{entry['elective']:<10} "
            f"{entry['roll_range']:<20}"
        )
    
    # Display seating matrices
    print("\n\nSeating Matrices:")
    for class_name, matrix in matrices.items():
        print(f"\n{class_name}:")
        for row in matrix:
            row_display = []
            for student in row:
                if student is None:
                    row_display.append("---")
                else:
                    roll = student.get('roll_no', '?')
                    row_display.append(f"R{roll:02d}")
            print(f"  [" + "] [".join(row_display) + "]")


def example_2_constraints():
    """Demonstrate constraint satisfaction."""
    print("\n" + "="*60)
    print("EXAMPLE 2: Constraint Satisfaction")
    print("="*60)
    
    # All students in same group - should test adjacency constraint
    students = [
        {'id': str(i), 'name': f'Student {i}', 'dept': 'CS', 'year': 1, 'sem': 1, 'elective': 'A', 'roll_no': i}
        for i in range(1, 7)
    ]
    
    classrooms = [
        {'class_name': 'Large Lab', 'rows': 3, 'cols': 3},
    ]
    
    summary, matrices = generate_seating(students, classrooms)
    
    print(f"\nInput: {len(students)} students from SAME group (CS, 1, 1, A)")
    print(f"Classroom: 3x3 grid (9 seats)")
    
    print("\nSeating Matrix (showing roll numbers):")
    matrix = matrices['Large Lab']
    for row in matrix:
        row_display = []
        for student in row:
            if student is None:
                row_display.append("---")
            else:
                row_display.append(f"R{student['roll_no']:02d}")
        print(f"  [" + "] [".join(row_display) + "]")
    
    print("\nNote: Same-group students should NOT sit adjacent (4-directional)")


def example_3_multiple_depts():
    """Demonstrate multiple departments."""
    print("\n" + "="*60)
    print("EXAMPLE 3: Multiple Departments")
    print("="*60)
    
    students = []
    roll_counter = 1
    
    for dept in ['CS', 'MECH', 'CIVIL', 'ELEC']:
        for i in range(5):
            students.append({
                'id': str(roll_counter),
                'name': f'{dept} Student {i+1}',
                'dept': dept,
                'year': 1,
                'sem': 1,
                'elective': ['A', 'B', 'C'][i % 3],
                'roll_no': roll_counter
            })
            roll_counter += 1
    
    classrooms = [
        {'class_name': 'Main Hall', 'rows': 5, 'cols': 4},
        {'class_name': 'Lab', 'rows': 3, 'cols': 3},
    ]
    
    summary, matrices = generate_seating(students, classrooms)
    
    print(f"\nInput: {len(students)} students from {len(set(s['dept'] for s in students))} departments")
    print(f"Total seats: {5*4 + 3*3} seats")
    
    print("\nAllocation Summary:")
    for entry in sorted(summary, key=lambda x: x['class_name']):
        print(f"  {entry['class_name']:15} {entry['dept']:10} "
              f"Y{entry['year']}S{entry['sem']} {entry['elective']:5} "
              f"Rolls: {entry['roll_range']}")


def example_4_pdf_generation():
    """Generate PDFs."""
    print("\n" + "="*60)
    print("EXAMPLE 4: PDF Generation")
    print("="*60)
    
    students = [
        {'id': str(i), 'name': f'Student {i}', 'dept': ['CS', 'MECH'][i%2],
         'year': 1, 'sem': 1, 'elective': ['A', 'B'][i%2], 'roll_no': i}
        for i in range(1, 11)
    ]
    
    classrooms = [
        {'class_name': 'Lab A', 'rows': 3, 'cols': 2},
        {'class_name': 'Lab B', 'rows': 2, 'cols': 2},
    ]
    
    summary, matrices = generate_seating(students, classrooms)
    
    print(f"\nGenerating PDFs...")
    
    pdf_gen = PDFGenerator()
    
    # Generate allocation PDF
    pdf_gen.generate_allocation_pdf(summary, 'example_allocation.pdf')
    print("✓ Created: example_allocation.pdf")
    
    # Generate seating PDF
    pdf_gen.generate_seating_pdf(matrices, 'example_seating.pdf')
    print("✓ Created: example_seating.pdf")


def main():
    """Run all examples."""
    print("\n" + "="*60)
    print("SEATING ALLOCATION SYSTEM - EXAMPLES")
    print("="*60)
    
    try:
        example_1_basic()
        example_2_constraints()
        example_3_multiple_depts()
        example_4_pdf_generation()
        
        print("\n" + "="*60)
        print("All examples completed successfully!")
        print("="*60)
    
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
