import logging
from typing import List, Dict, Tuple
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


class SeatingAllocator:

    def __init__(self, students: List[Dict], classrooms: List[Dict]):
        self.students = students
        self.classrooms = classrooms

        # Debug output
        print("\n" + "=" * 70)
        print("SEATING ALLOCATOR INITIALIZATION")
        print("=" * 70)
        print(f"Total Students: {len(self.students)}")
        print("\nClassroom Configuration:")
        print("-" * 70)

        total_capacity = 0
        for r in self.classrooms:
            benches = r["rows"] * r["cols"]
            students_per_bench = r.get("students_per_bench", 1)
            capacity = benches * students_per_bench
            total_capacity += capacity
            print(
                f"  {r['class_name']:20} | {r['rows']}x{r['cols']}={benches} benches x "
                f"{students_per_bench} students/bench = {capacity} capacity"
            )

        print("-" * 70)
        print(f"Total Capacity: {total_capacity}")
        print(f"Status: {'OK' if total_capacity >= len(self.students) else 'INSUFFICIENT'}")
        print("=" * 70 + "\n")

    # --------------------------------------------------------
    # MAIN ALLOCATION METHOD (CORRECTED)
    # --------------------------------------------------------
    def generate_seating(self):
        from collections import defaultdict, deque
        students = self.students
        classrooms = self.classrooms

        # 1. Group students by (year, dept), sort by roll
        grouped = defaultdict(list)
        for s in students:
            key = (s['year'], s['dept'])
            grouped[key].append(s)
        for key in grouped:
            grouped[key].sort(key=lambda x: int(x['roll_no']))

        # 2. Prepare ordered group list (year, dept)
        group_order = sorted(grouped.keys(), key=lambda x: (x[0], str(x[1]).upper()))
        group_queue = deque(group_order)

        allocation_summary = []
        seating_matrices = {}

        # 3. Allocate classroom by classroom
        student_ptrs = {key: 0 for key in group_order}
        group_idx = 0
        total_students = sum(len(grouped[k]) for k in group_order)
        placed_students = 0

        for classroom in classrooms:
            rows = classroom['rows']
            cols = classroom['cols']
            students_per_bench = classroom.get('students_per_bench', 1)
            class_name = classroom['class_name']

            # Initialize empty matrix
            matrix = [[[] for _ in range(cols)] for _ in range(rows)]

            col = 0
            while col < cols and placed_students < total_students:
                # Fill column top to bottom
                for row in range(rows):
                    bench_students = []
                    
                    # Fill each bench by cycling through groups
                    for _ in range(students_per_bench):
                        # Find next non-exhausted group
                        attempts = 0
                        while attempts < len(group_order):
                            group_key = group_order[group_idx % len(group_order)]
                            group = grouped[group_key]
                            ptr = student_ptrs[group_key]
                            
                            if ptr < len(group):
                                # Found non-exhausted group
                                student = group[ptr]
                                ptr += 1
                                placed_students += 1
                                student['label'] = f"{student['year']}-{student['dept']}-{student['roll_no']}"
                                bench_students.append(student)
                                allocation_summary.append({
                                    'year': student['year'],
                                    'dept': student['dept'],
                                    'roll_no': student['roll_no'],
                                    'class_name': class_name
                                })
                                student_ptrs[group_key] = ptr
                                group_idx += 1
                                break
                            else:
                                # Group exhausted, move to next
                                group_idx += 1
                                attempts += 1
                        
                        if attempts >= len(group_order):
                            # All groups exhausted
                            break
                    
                    matrix[row][col] = bench_students
                    if placed_students >= total_students:
                        break
                
                col += 1

            seating_matrices[class_name] = matrix
            # If all students placed, break
            if placed_students >= total_students:
                break

        return allocation_summary, seating_matrices

# --------------------------------------------------------
# Wrapper function (used by views)
# --------------------------------------------------------
def generate_seating(students: List[Dict], classrooms: List[Dict]) -> Tuple[List[Dict], Dict]:
    allocator = SeatingAllocator(students, classrooms)
    return allocator.generate_seating()