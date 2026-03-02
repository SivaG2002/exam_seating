import unittest

from seating_app.seating_algorithm import arrange_seating


class TestSimpleArrangement(unittest.TestCase):
    def test_column_grouping_and_codes(self):
        # three categories: (8, 'ME'), (4, 'CSE A'), (6, 'CSE')
        students = [
            {'year': 8, 'dept': 'ME', 'roll_no': 11},
            {'year': 8, 'dept': 'ME', 'roll_no': 12},
            {'year': 8, 'dept': 'ME', 'roll_no': 13},
            {'year': 4, 'dept': 'CSE A', 'roll_no': 46},
            {'year': 4, 'dept': 'CSE A', 'roll_no': 47},
            {'year': 6, 'dept': 'CSE', 'roll_no': 46},
            {'year': 6, 'dept': 'CSE', 'roll_no': 47},
        ]
        matrix = arrange_seating(students)

        # Should produce codes in format dept_year_roll (e.g. ME_8_11)
        import re
        pattern = re.compile(r'^[A-Za-z0-9]+_[0-9]+_[0-9]+$')
        flat = [code for row in matrix for code in row if code]
        self.assertTrue(all(pattern.match(c) for c in flat))
        # verify group columns: dept+year should be consistent down each column
        cols = list(zip(*matrix)) if matrix else []
        for col in cols:
            groups = set()
            for code in col:
                if not code:
                    continue
                parts = code.split('_')
                groups.add((parts[0], parts[1]))
            self.assertLessEqual(len(groups), 1)

    def test_handles_missing_rolls_and_sequences(self):
        # use list-of-lists, some missing roll numbers
        rows = [
            [1, 'Alice', 'ME', 8],
            [3, 'Bob', 'ME', 8],
            [2, 'Carol', 'CSE', 6],
            [5, 'Dave', 'CSE', 6],
        ]
        matrix = arrange_seating(rows)
        # should not crash, and roll 4 is simply skipped
        flat = [cell for row in matrix for cell in row if cell]
        self.assertIn('ME_8_01', flat)
        self.assertIn('CSE_6_02', flat)

    def test_empty_input(self):
        self.assertEqual(arrange_seating([]), [])

    def test_none_fallback(self):
        # falls back to mongodb; we cannot connect, but should not raise
        try:
            _ = arrange_seating(None)
        except Exception:
            self.fail("arrange_seating(None) raised unexpected exception")


if __name__ == '__main__':
    unittest.main()
