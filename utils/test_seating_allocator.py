"""
Unit tests for seating allocation module.
"""

import unittest
from utils.seating_allocator import generate_seating


class TestSeatingAllocator(unittest.TestCase):
    """Test suite for seating allocation."""
    
    def setUp(self):
        """Setup test data."""
        # Sample students
        self.students = [
            {'id': '1', 'dept': 'CS', 'year': 1, 'sem': 1, 'elective': 'A', 'roll_no': 1, 'name': 'Alice'},
            {'id': '2', 'dept': 'CS', 'year': 1, 'sem': 1, 'elective': 'A', 'roll_no': 2, 'name': 'Bob'},
            {'id': '3', 'dept': 'CS', 'year': 1, 'sem': 1, 'elective': 'B', 'roll_no': 3, 'name': 'Charlie'},
            {'id': '4', 'dept': 'MECH', 'year': 1, 'sem': 1, 'elective': 'A', 'roll_no': 4, 'name': 'David'},
            {'id': '5', 'dept': 'MECH', 'year': 1, 'sem': 1, 'elective': 'A', 'roll_no': 5, 'name': 'Eve'},
            {'id': '6', 'dept': 'CIVIL', 'year': 1, 'sem': 1, 'elective': 'C', 'roll_no': 6, 'name': 'Frank'},
        ]
        
        # Sample classrooms
        self.classrooms = [
            {'class_name': 'Lab A', 'rows': 3, 'cols': 3},
            {'class_name': 'Lab B', 'rows': 2, 'cols': 3},
        ]
    
    def test_allocation_basic(self):
        """Test basic allocation."""
        summary, matrices = generate_seating(self.students, self.classrooms)
        
        self.assertIsNotNone(summary)
        self.assertIsNotNone(matrices)
        self.assertEqual(len(matrices), 2)
    
    def test_allocation_returns_all_students(self):
        """Test that all students are allocated."""
        summary, matrices = generate_seating(self.students, self.classrooms)
        
        # Count allocated students
        total_allocated = sum(len(entry['roll_range'].split(',')) for entry in summary)
        self.assertEqual(total_allocated, len(self.students))
    
    def test_allocation_no_exceeded_capacity(self):
        """Test that classroom capacity is not exceeded."""
        summary, matrices = generate_seating(self.students, self.classrooms)
        
        for class_name, matrix in matrices.items():
            total_seats = len(matrix) * len(matrix[0]) if matrix else 0
            occupied = sum(1 for row in matrix for cell in row if cell is not None)
            self.assertLessEqual(occupied, total_seats)
    
    def test_allocation_not_enough_seats(self):
        """Test error when insufficient seats."""
        students = self.students * 3  # Triple the students
        
        with self.assertRaises(ValueError):
            generate_seating(students, self.classrooms)
    
    def test_allocation_empty_students(self):
        """Test with empty student list."""
        summary, matrices = generate_seating([], self.classrooms)
        self.assertEqual(len(summary), 0)
        self.assertEqual(len(matrices), 0)
    
    def test_roll_compression(self):
        """Test roll number compression."""
        from utils.seating_allocator import SeatingAllocator
        
        allocator = SeatingAllocator(self.students, self.classrooms)
        rolls = [1, 2, 3, 5, 6, 7, 8, 10]
        compressed = allocator._compress_rolls(rolls)
        
        self.assertIn('1-3', compressed)
        self.assertIn('5-8', compressed)
        self.assertIn('10', compressed)


class TestSeatingConstraints(unittest.TestCase):
    """Test constraint satisfaction."""
    
    def test_same_group_not_adjacent(self):
        """Test that same groups are not placed adjacent."""
        # All students in same group
        students = [
            {'id': str(i), 'dept': 'CS', 'year': 1, 'sem': 1, 'elective': 'A', 
             'roll_no': i, 'name': f'Student{i}'}
            for i in range(1, 6)
        ]
        
        classrooms = [
            {'class_name': 'Lab A', 'rows': 3, 'cols': 2},
        ]
        
        summary, matrices = generate_seating(students, classrooms)
        
        # Check that no two students from same group sit adjacent
        matrix = matrices['Lab A']
        for i in range(len(matrix)):
            for j in range(len(matrix[0])):
                if matrix[i][j] is None:
                    continue
                
                student = matrix[i][j]
                student_group = (student['dept'], student['year'], student['sem'], student['elective'])
                
                # Check adjacent cells
                neighbors = []
                if j > 0 and matrix[i][j-1]:
                    neighbors.append(matrix[i][j-1])
                if j < len(matrix[0]) - 1 and matrix[i][j+1]:
                    neighbors.append(matrix[i][j+1])
                if i > 0 and matrix[i-1][j]:
                    neighbors.append(matrix[i-1][j])
                if i < len(matrix) - 1 and matrix[i+1][j]:
                    neighbors.append(matrix[i+1][j])
                
                for neighbor in neighbors:
                    neighbor_group = (neighbor['dept'], neighbor['year'], neighbor['sem'], neighbor['elective'])
                    # For same group, should not be adjacent (unless different electives)
                    if student_group == neighbor_group:
                        self.fail(f"Adjacent same-group students at ({i},{j})")


if __name__ == '__main__':
    unittest.main()
