from seating_app.seating_algorithm import arrange_seating
# mimic temp_students as rows, columns list
temp_students = [[101, 'John', 'ME', 8, '', '', 11],[102, 'Jane', 'CSE', 6, '', '', 2]]
columns = ['ID', 'Name', 'Department', 'Year', 'Sem', 'Elective', 'Class Roll']
structured = []
for row in temp_students:
    data = {}
    for col_name, cell in zip(columns, row):
        key = col_name.strip().lower().replace(' ', '_')
        data[key] = cell
    norm = {
        'year': data.get('year') or data.get('sem') or data.get('year_of_study') or 0,
        'dept': data.get('department') or data.get('dept') or '',
        'roll_no': data.get('roll_no') or data.get('roll') or data.get('class_roll') or data.get('id') or ''
    }
    structured.append(norm)

print('structured', structured)
print('matrix', arrange_seating(structured))
