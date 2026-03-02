# Example seating algorithm using only pymongo
from utils.mongo import get_mongo_client

def arrange_seating(students=None):
    """Produce a bench‑style seating layout based on department/year.

    The algorithm used for the simple preview page and for manual testing
    groups students by (year,dept) and assigns each group to its own column.
    Within a column the rows are ordered by roll number.  Each bench (a
    horizontal row across all columns) therefore contains at most one student
    from every department‑year combination, satisfying the "no two students
    from same year+dept on the same bench" rule.  Vertically, students of the
    same group sit back‑to‑back as requested.

    The returned value is a list of lists (matrix) where each inner list
    represents a bench, and each element is either a formatted code string
    (e.g. ``S8ME11``) or ``None`` for an empty seat.  The number of columns is
    equal to the number of distinct (year,dept) groups present.

    Args:
        students: optional sequence containing student records.  The items may
            be dicts with at least ``'year'``, ``'dept'`` and ``'roll_no'``
            keys, or simple sequences (e.g. rows of values) in which case the
            function attempts to guess the relevant fields.

    The logic is intentionally kept simple; it does **not** perform any
    classroom/bench‑capacity calculations.  If ``students`` is ``None`` the
    function will fall back to fetching documents from MongoDB (this was the
    original behaviour and is preserved for backwards compatibility).
    """
    # helper to normalise a single student entry into a dict
    def _to_dict(entry):
        if isinstance(entry, dict):
            return entry
        # assume sequence; try to extract by position or name hints
        cols = ['roll_no', 'name', 'dept', 'year', 'sem', 'elective']
        # best effort: create mapping by index
        d = {}
        for i, val in enumerate(entry):
            if i < len(cols):
                d[cols[i]] = val
        return d

    try:
        if students is None:
            client = get_mongo_client()
            db = client['exam_seating_db']
            students = list(db.students.find())

        # Normalise all records
        norm = [_to_dict(s) for s in students]

        # Group by (year,dept)
        from collections import defaultdict
        groups = defaultdict(list)
        for s in norm:
            year = s.get('year')
            dept = s.get('dept', '')
            if isinstance(dept, str):
                dept = dept.strip()
            key = (year, dept)
            groups[key].append(s)

        # Sort each group by roll number (skipping invalid)
        for key, grp in groups.items():
            grp.sort(key=lambda x: int(x.get('roll_no') or 0))

        # Order columns consistently (year ascending, then dept lexicographically)
        sorted_keys = sorted(groups.keys(), key=lambda x: (x[0] or 0, x[1] or ''))
        columns = [groups[k] for k in sorted_keys]

        # determine number of benches (rows) required
        benches = max((len(col) for col in columns), default=0)

        # build the matrix: benches × num_columns
        matrix = []
        for row in range(benches):
            bench = []
            for col in columns:
                if row < len(col):
                    stu = col[row]
                    yr = stu.get('year', '')
                    dp_raw = stu.get('dept', '')
                    # enforce department format: always uppercase, no spaces
                    dp = str(dp_raw).strip().replace(' ', '').upper()
                    rl = stu.get('roll_no', '')
                    # pad roll number to two digits if numeric
                    try:
                        rl_int = int(rl)
                        rl_fmt = f"{rl_int:02d}"
                    except Exception:
                        rl_fmt = str(rl)
                    bench.append(f"{dp}_{yr}_{rl_fmt}")
                else:
                    bench.append(None)
            matrix.append(bench)

        return matrix
    except Exception as e:
        print(f"[ERROR] Seating arrangement failed: {e}")
        return []
