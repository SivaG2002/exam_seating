
from django.shortcuts import render, redirect
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.http import HttpResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
import os
import csv
import io
import logging
from openpyxl import Workbook
from utils.excel_parser import parse_excel_file
from utils.mongo import get_mongo_client
from seating_app.seating_algorithm import arrange_seating
from .models import ClassRoom, Teacher, Student
from .forms import ClassRoomForm, TeacherForm, LoginForm, SignUpForm
from django.http import JsonResponse
from django.db import connection

logger = logging.getLogger(__name__)

def landing(request):
    """Render the landing/home page (index.html)"""
    return render(request, 'index.html')

def user_login(request):
    """Handle user login"""
    if request.user.is_authenticated:
        return redirect('landing')
    
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {user.first_name or user.username}!')
                return redirect('landing')
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = LoginForm()
    
    return render(request, 'login.html', {'form': form})

def user_logout(request):
    """Handle user logout"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('landing')

def user_signup(request):
    """Handle user registration"""
    if request.user.is_authenticated:
        return redirect('landing')
    
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome {user.first_name or user.username}! Your account has been created.')
            return redirect('landing')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = SignUpForm()
    
    return render(request, 'signup.html', {'form': form})

from django.http import HttpResponse
import csv


from django.core.paginator import Paginator


def upload_excel(request):
    excel_data = None
    columns = []
    years = set()
    departments = set()
    error = None
    filtered_data = None
    selected_years = []
    selected_departments = []
    selected_format = 'csv'
    temp_students = request.session.get('temp_students', [])
    temp_count = len(temp_students)
    seating_result = None
    has_uploaded = 'uploaded_file_path' in request.session

    # first handle file upload
    if request.method == 'POST' and request.FILES.get('excel_file'):
        try:
            excel_file = request.FILES['excel_file']
            fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'uploads'))
            filename = fs.save(excel_file.name, excel_file)
            file_path = fs.path(filename)
            request.session['uploaded_file_path'] = file_path
            print(f"[DEBUG] Uploaded file saved to: {file_path}")
            columns, excel_data = parse_excel_file(file_path)
            # if the user uploaded a file with only two columns we can't magically recover a name column,
            # so warn and insert an empty 'Name' column so later screens have a consistent layout.
            if len(columns) < 3:
                messages.warning(request,
                    f"Uploaded spreadsheet contains only {len(columns)} column(s) ({', '.join(columns)}). "
                    "Please include at least Roll number, Student name and Year.")
            if len(columns) == 2 and columns[1].lower().startswith('year'):
                # uploaded file only had roll number + a composite code column
                # attempt to split code into department/year/batch roll so UI shows
                # separate fields.  We won't invent a student name.
                new_data = []
                for r in excel_data:
                    roll = r[0] if len(r) > 0 else ''
                    code = r[1] if len(r) > 1 else ''
                    dept = ''
                    year_val = ''
                    batch = ''
                    if isinstance(code, str) and '_' in code:
                        parts = code.split('_')
                        if parts:
                            dept = parts[0]
                        if len(parts) > 1:
                            year_val = parts[1]
                        if len(parts) > 2:
                            batch = parts[2]
                    else:
                        # if no underscores just treat as year
                        year_val = code
                    # produce row with roll, blank name, dept, year, batch
                    new_data.append([roll, '', dept, year_val, batch])
                excel_data = new_data
                columns = ['Roll', 'Name', 'Department', 'Year', 'Batch Roll']
            # persist header names so later screens know what fields came from the file
            request.session['student_columns'] = columns
            request.session['page_data'] = excel_data  # keep for pagination
            print(f"[DEBUG] Detected columns: {columns}")
            # determine indexes for year/department based on headers
            yr_idx = None
            dept_idx = None
            if 'Year' in columns:
                yr_idx = columns.index('Year')
            if 'Department' in columns:
                dept_idx = columns.index('Department')
            for row in excel_data:
                if yr_idx is not None and yr_idx < len(row) and row[yr_idx]:
                    years.add(str(row[yr_idx]))
                if dept_idx is not None and dept_idx < len(row) and row[dept_idx]:
                    departments.add(str(row[dept_idx]))
            years = sorted(years)
            departments = sorted(departments)
        except Exception as e:
            error = f"Error processing Excel file: {str(e)}"
            print(f"[ERROR] {error}")
    # handle filtering or export action
    elif request.method == 'POST' and request.POST.get('action'):
        action = request.POST.get('action')
        selected_years = request.POST.getlist('years')
        selected_departments = request.POST.getlist('departments')
        export_format = request.POST.get('format', 'csv')
        selected_format = export_format
        # reload original data from session file path
        file_path = request.session.get('uploaded_file_path')
        if file_path:
            try:
                columns, excel_data = parse_excel_file(file_path)
                # update persisted header in case user reloaded/filter
                request.session['student_columns'] = columns
                request.session['page_data'] = excel_data
                for row in excel_data:
                    if len(row) > 2:
                        if row[1]: years.add(str(row[1]))
                        if row[2]: departments.add(str(row[2]))
                years = sorted(years)
                departments = sorted(departments)

                # filter rows
                def matches(r):
                    yr_ok = not selected_years or str(r[1]) in selected_years
                    dept_ok = not selected_departments or str(r[2]) in selected_departments
                    return yr_ok and dept_ok

                filtered_data = [r for r in excel_data if matches(r)]
                request.session['page_data'] = filtered_data

                if action == 'export':
                    if export_format == 'csv':
                        response = HttpResponse(content_type='text/csv')
                        response['Content-Disposition'] = 'attachment; filename="filtered_students.csv"'
                        writer = csv.writer(response)
                        writer.writerow(columns)
                        writer.writerows(filtered_data)
                        return response
                    elif export_format == 'xlsx':
                        bio = io.BytesIO()
                        wb = Workbook()
                        ws = wb.active
                        ws.append(columns)
                        for r in filtered_data:
                            ws.append(list(r))
                        wb.save(bio)
                        bio.seek(0)
                        response = HttpResponse(bio.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                        response['Content-Disposition'] = 'attachment; filename="filtered_students.xlsx"'
                        return response
                elif action == 'add':
                    # append filtered rows to temporary selection in session
                    if filtered_data:
                        stored = request.session.get('temp_students', [])
                        added = 0
                        for r in filtered_data:
                            row_list = list(r)
                            # skip completely empty rows
                            if not any(cell not in (None, "") for cell in row_list):
                                continue
                            # avoid duplicates
                            if row_list in stored:
                                continue
                            stored.append(row_list)
                            added += 1
                        request.session['temp_students'] = stored
                        temp_students = stored
                        temp_count = len(stored)
                        if added > 0:
                            messages.success(request, f"{added} row(s) added to temporary selection.")
                elif action == 'clear':
                    request.session['temp_students'] = []
                    request.session.pop('student_columns', None)
                    temp_students = []
                    temp_count = 0
            except Exception as e:
                error = f"Error processing Excel file for filtering: {str(e)}"
                print(f"[ERROR] {error}")

    # pagination support (GET parameter)
    page_obj = None
    page_num = request.GET.get('page')
    # only use page_data if a file was uploaded in this session
    all_data = request.session.get('page_data') if has_uploaded else None
    if all_data:
        paginator = Paginator(all_data, 20)
        page_obj = paginator.get_page(page_num)
        # override excel_data for template with page items
        excel_data = list(page_obj)

    return render(request, 'upload.html', {
        'excel_data': filtered_data or excel_data,
        'has_uploaded': has_uploaded,
        'columns': columns,
        'years': years,
        'departments': departments,
        'error': error,
        'selected_years': selected_years,
        'selected_departments': selected_departments,
        'selected_format': selected_format,
        'temp_count': temp_count,
        'temp_students': temp_students,
        'seating_result': seating_result,
        'page_obj': page_obj,
    })


def class_details(request):
    """Manage class room details: add, edit, delete, import from Excel."""
    error = None
    form = ClassRoomForm()
    # if editing via GET param
    edit_id = request.GET.get('edit')
    if edit_id:
        try:
            instance = ClassRoom.objects.get(pk=edit_id)
            form = ClassRoomForm(instance=instance)
        except ClassRoom.DoesNotExist:
            error = 'ClassRoom not found for editing.'
    # handle post actions
    if request.method == 'POST':
        if 'add' in request.POST or 'update' in request.POST:
            # determine if updating
            cid = request.POST.get('id')
            if cid:
                try:
                    instance = ClassRoom.objects.get(pk=cid)
                except ClassRoom.DoesNotExist:
                    error = 'ClassRoom not found.'
                    instance = None
            else:
                instance = None
            form = ClassRoomForm(request.POST, instance=instance)
            if form.is_valid():
                form.save()
                return redirect('class_details')
        elif 'delete' in request.POST:
            cid = request.POST.get('id')
            try:
                ClassRoom.objects.get(pk=cid).delete()
                return redirect('class_details')
            except ClassRoom.DoesNotExist:
                error = 'ClassRoom not found.'
        elif 'upload' in request.POST and request.FILES.get('excel_file'):
            excel_file = request.FILES['excel_file']
            try:
                fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'uploads'))
                filename = fs.save(excel_file.name, excel_file)
                file_path = fs.path(filename)
                _, rows = parse_excel_file(file_path)
                # expecting first column name, second capacity, optional third: num_students
                for r in rows:
                    if len(r) >= 2:
                        name = r[0]
                        try:
                            capacity = int(r[1])
                        except ValueError:
                            capacity = 0
                        num_students = 0
                        if len(r) >= 3:
                            try:
                                num_students = int(r[2])
                            except ValueError:
                                num_students = 0
                        ClassRoom.objects.update_or_create(name=name, defaults={'capacity': capacity, 'num_students': num_students})
                return redirect('class_details')
            except Exception as e:
                error = f"Error importing class rooms: {e}"
    # paginate class rooms list
    page_obj = None
    all_classes = ClassRoom.objects.all().order_by('name')
    paginator = Paginator(all_classes, 20)
    page_num = request.GET.get('page')
    page_obj = paginator.get_page(page_num)

    return render(request, 'class_details.html', {
        'form': form,
        'error': error,
        'page_obj': page_obj,
    })


def teacher_page(request):
    """Manage teachers: add, edit, delete, import from Excel.
    Also allow selecting existing teachers into the temp set."""
    error = None
    form = TeacherForm()
    edit_id = request.GET.get('edit')
    if edit_id:
        try:
            instance = Teacher.objects.get(pk=edit_id)
            form = TeacherForm(instance=instance)
        except Teacher.DoesNotExist:
            error = 'Teacher not found for editing.'

    if request.method == 'POST':
        # selection actions take priority if present
        if request.POST.get('action'):
            action = request.POST.get('action')
            selected_ids = request.POST.getlist('selected_teachers')
            if action == 'add':
                if selected_ids:
                    sel_teachers = Teacher.objects.filter(id__in=selected_ids)
                    # persist header
                    request.session['temp_teacher_columns'] = ['ID', 'Name', 'Subject', 'Department', 'Email', 'Phone']
                    stored = request.session.get('temp_teachers', [])
                    for t in sel_teachers:
                        stored.append([t.id, t.name, t.subject, t.department, t.email, t.phone])
                    request.session['temp_teachers'] = stored
            elif action == 'clear':
                request.session['temp_teachers'] = []
                request.session.pop('temp_teacher_columns', None)
        elif 'add' in request.POST or 'update' in request.POST:
            tid = request.POST.get('id')
            if tid:
                try:
                    instance = Teacher.objects.get(pk=tid)
                except Teacher.DoesNotExist:
                    instance = None
            else:
                instance = None
            form = TeacherForm(request.POST, instance=instance)
            if form.is_valid():
                form.save()
                return redirect('teacher_page')
        elif 'delete' in request.POST:
            tid = request.POST.get('id')
            try:
                Teacher.objects.get(pk=tid).delete()
                return redirect('teacher_page')
            except Teacher.DoesNotExist:
                error = 'Teacher not found.'
        elif 'upload' in request.POST and request.FILES.get('excel_file'):
            excel_file = request.FILES['excel_file']
            try:
                fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'uploads'))
                filename = fs.save(excel_file.name, excel_file)
                file_path = fs.path(filename)
                _, rows = parse_excel_file(file_path)
                # expecting columns: name, subject, department, email, phone (email & phone optional)
                for r in rows:
                    if len(r) >= 1:
                        name = r[0]
                        subject = r[1] if len(r) >= 2 else ''
                        department = r[2] if len(r) >= 3 else ''
                        email = r[3] if len(r) >= 4 else ''
                        phone = r[4] if len(r) >= 5 else ''
                        Teacher.objects.update_or_create(
                            name=name,
                            defaults={'subject': subject, 'department': department, 'email': email, 'phone': phone}
                        )
                return redirect('teacher_page')
            except Exception as e:
                error = f"Error importing teachers: {e}"

    # paginate teachers
    all_teachers = Teacher.objects.all().order_by('name')
    paginator = Paginator(all_teachers, 20)
    page_num = request.GET.get('page')
    page_obj = paginator.get_page(page_num)

    return render(request, 'teacher.html', {
        'form': form,
        'error': error,
        'page_obj': page_obj,
    })


def summary_page(request):
    """Display summary of all selections: students, classrooms, teachers."""
    temp_students = request.session.get('temp_students', [])
    temp_classrooms = request.session.get('temp_classrooms', [])
    temp_teachers = request.session.get('temp_teachers', [])
    seating_distribution = request.session.get('temp_seating_distribution', {})

    # original column headers (if any)
    student_columns = request.session.get('student_columns', ['Roll', 'Name', 'Subject', 'Department', 'Year', 'Admission', 'Class Roll', 'Sem', 'Elective'])
    teacher_columns = request.session.get('temp_teacher_columns', ['ID', 'Name', 'Subject', 'Department', 'Email', 'Phone'])
    orig_class_columns = request.session.get('temp_classroom_columns', ['ID', 'Name', 'Capacity'])

    # filter out columns user requested to hide
    excluded = {'Batch', 'Roll', 'Batch Roll', 'Elective', 'Reg. No', 'Admission'}
    # build filtered student list
    filtered_students = []
    for row in temp_students:
        newrow = []
        for col,cell in zip(student_columns, row):
            if col not in excluded:
                newrow.append(cell)
        filtered_students.append(newrow)
    # also filter header list
    display_student_columns = [col for col in student_columns if col not in excluded]

    # build classrooms list by appending bench info to each stored row
    classrooms_with_ratio = []
    for row in temp_classrooms:
        try:
            classroom_data = list(row)
            if len(classroom_data) < 1:
                classrooms_with_ratio.append(classroom_data)
                continue

            classroom_id = classroom_data[0]
            # look up bench configuration
            bench_rows = 6
            bench_columns = 4
            try:
                classroom_obj = ClassRoom.objects.get(id=classroom_id)
                bench_rows = classroom_obj.bench_rows
                bench_columns = classroom_obj.bench_columns
            except ClassRoom.DoesNotExist:
                pass

            students_per_bench = seating_distribution.get(str(classroom_id), 0)
            total_benches = bench_rows * bench_columns
            calculated_capacity = total_benches * students_per_bench

            # append computed values after original data
            new_row = classroom_data + [bench_rows, bench_columns, total_benches, students_per_bench, calculated_capacity]
            classrooms_with_ratio.append(new_row)
        except Exception:
            classrooms_with_ratio.append(list(row))

    # assemble classroom_columns by combining original headers with analysis fields
    classroom_columns = orig_class_columns + ['Rows', 'Columns', 'Benches', 'Students Per Bench', 'Capacity']

    # filter out unwanted classroom columns including capacity and avoid duplicates
    excluded_cls = {'Rows', 'Columns', 'Capacity'}
    display_classroom_columns = []
    keep_indices = []
    for idx, col in enumerate(classroom_columns):
        if col in excluded_cls:
            continue
        if col in display_classroom_columns:
            # skip duplicates (e.g. second Capacity)
            continue
        display_classroom_columns.append(col)
        keep_indices.append(idx)

    # apply same filtering to each row
    filtered_classrooms = []
    for row in classrooms_with_ratio:
        filtered_row = [row[i] for i in keep_indices if i < len(row)]
        filtered_classrooms.append(filtered_row)

    return render(request, 'summary.html', {
        'temp_students': filtered_students,
        'temp_classrooms': filtered_classrooms,
        'temp_teachers': temp_teachers,
        'student_columns': display_student_columns,
        'classroom_columns': display_classroom_columns,
        'teacher_columns': teacher_columns,
        'student_count': len(temp_students),  # count unchanged
        'classroom_count': len(classrooms_with_ratio),
        'teacher_count': len(temp_teachers),
    })


def db_status(request):
    """Return JSON status of the default database connection."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return JsonResponse({'status': 'ok', 'connected': True})
    except Exception as e:
        return JsonResponse({'status': 'error', 'connected': False, 'error': str(e)})


def student_details(request):
    """Display the temp set of selected students and allow run seating algorithm."""
    temp_students = request.session.get('temp_students', [])
    seating_result = None
    # prefer header saved from upload or fetch; fall back to legacy static list
    columns = request.session.get('student_columns', ['Roll', 'Name', 'Subject', 'Department', 'Year', 'Admission', 'Class Roll', 'Sem', 'Elective'])

    # filter unwanted columns for display as well
    excluded = {'Batch', 'Roll', 'Batch Roll', 'Elective', 'Reg. No', 'Admission'}
    display_columns = [c for c in columns if c not in excluded]
    filtered_students = []
    for row in temp_students:
        newrow = []
        for col,cell in zip(columns, row):
            if col not in excluded:
                newrow.append(cell)
        filtered_students.append(newrow)

    # retain columns exactly as stored; do not trim or filter
    # if some rows are shorter than the header list, blanks will simply render in the table

    if request.method == 'POST' and request.POST.get('action') == 'run':
        # convert row lists from session into dicts before passing to algorithm
        structured = []
        for row in temp_students:
            if isinstance(row, (list, tuple)):
                data = {}
                for col_name, cell in zip(columns, row):
                    # normalise header to snake_case keys
                    key = col_name.strip().lower().replace(' ', '_')
                    data[key] = cell
                # ensure mandatory keys exist with sensible fallbacks
                norm = {
                    'year': data.get('year') or data.get('sem') or data.get('year_of_study') or 0,
                    'dept': data.get('department') or data.get('dept') or '',
                    'roll_no': data.get('roll_no') or data.get('roll') or data.get('class_roll') or data.get('id') or ''
                }
                structured.append(norm)
            else:
                structured.append(row)
        seating_result = arrange_seating(structured)

    return render(request, 'student_details.html', {
        'temp_students': filtered_students,
        'columns': display_columns,
        'temp_count': len(temp_students),
        'seating_result': seating_result,
    })


def classroom_selection(request):
    """Select classrooms from DB and add to temp set."""
    error = None
    classrooms_qs = ClassRoom.objects.all().order_by('name')
    selected_names = []
    filtered_count = None

    # handle actions via POST
    if request.method == 'POST' and request.POST.get('action'):
        action = request.POST.get('action')
        selected_names = request.POST.getlist('names')
        selected_ids = request.POST.getlist('selected_classrooms')

        # build queryset based on checkbox selection first
        if selected_ids:
            try:
                selected_ids_int = [int(i) for i in selected_ids if i.isdigit()]
                filtered_qs = classrooms_qs.filter(id__in=selected_ids_int)
            except ValueError:
                filtered_qs = classrooms_qs.none()
        else:
            # fall back to name filters if no explicit selections provided
            filtered_qs = classrooms_qs
            if selected_names:
                filtered_qs = filtered_qs.filter(name__in=selected_names)

        if action == 'add':
            stored = request.session.get('temp_classrooms', [])
            # update columns to match DB output (may overwrite previous)
            request.session['temp_classroom_columns'] = ['ID', 'Name', 'Capacity', 'Num Students']
            for c in filtered_qs:
                stored.append([c.id, c.name, c.capacity, c.num_students])
            request.session['temp_classrooms'] = stored
            classrooms = list(filtered_qs)
            filtered_count = len(classrooms)
        elif action == 'clear':
            request.session['temp_classrooms'] = []
            request.session.pop('temp_classroom_columns', None)
            classrooms = list(classrooms_qs)
            filtered_count = len(classrooms)
        else:
            classrooms = list(classrooms_qs)

    else:
        classrooms = list(classrooms_qs)

    # collect classroom names for filter dropdown
    names = sorted([c.name for c in classrooms_qs])

    return render(request, 'classroom_selection.html', {
        'classrooms': classrooms,
        'names': names,
        'selected_names': selected_names,
        'temp_count': len(request.session.get('temp_classrooms', [])),
        'error': error,
        'filtered_count': filtered_count,
    })


def classroom_details_view(request):
    """Display the temp set of selected classrooms."""
    temp_classrooms = request.session.get('temp_classrooms', [])
    # use column names stored in session; fallback to simple default
    columns = request.session.get('temp_classroom_columns', ['ID', 'Name', 'Capacity'])

    # drop any unwanted columns (ID and Num Students) before display
    remove_names = {'ID', 'Num Students'}
    keep_indices = [i for i, col in enumerate(columns) if col not in remove_names]
    filtered_cols = [columns[i] for i in keep_indices]
    filtered_rooms = []
    for row in temp_classrooms:
        filtered_rooms.append([row[i] for i in keep_indices if i < len(row)])

    return render(request, 'classroom_details.html', {
        'temp_classrooms': filtered_rooms,
        'columns': filtered_cols,
        'temp_count': len(filtered_rooms),
    })


def teacher_selection_index(request):
    """Landing page for teacher selection: choose Excel upload or fetch from DB."""
    return render(request, 'teacher_selection_index.html', {})


def upload_teacher_excel(request):
    """Upload and select teachers from Excel file."""
    excel_data = None
    columns = []
    error = None
    temp_teachers = request.session.get('temp_teachers', [])
    temp_count = len(temp_teachers)
    has_uploaded = 'uploaded_teacher_file_path' in request.session

    # handle file upload
    if request.method == 'POST' and request.FILES.get('excel_file'):
        try:
            excel_file = request.FILES['excel_file']
            fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'uploads'))
            filename = fs.save(excel_file.name, excel_file)
            file_path = fs.path(filename)
            request.session['uploaded_teacher_file_path'] = file_path
            print(f"[DEBUG] Uploaded teacher file saved to: {file_path}")
            columns, excel_data = parse_excel_file(file_path)
            request.session['teacher_page_data'] = excel_data
            print(f"[DEBUG] Detected columns: {columns}")
        except Exception as e:
            error = f"Error processing Excel file: {str(e)}"
            print(f"[ERROR] {error}")
    # handle filter/add actions
    elif request.method == 'POST' and request.POST.get('action'):
        action = request.POST.get('action')
        file_path = request.session.get('uploaded_teacher_file_path')
        if file_path:
            try:
                columns, excel_data = parse_excel_file(file_path)
                request.session['teacher_page_data'] = excel_data

                if action == 'add':
                    if excel_data:
                        # store header info for later display
                        request.session['temp_teacher_columns'] = columns
                        # get selected indices from POST
                        selected_indices = request.POST.getlist('selected_teachers')
                        selected_indices_set = set(int(i) for i in selected_indices if i.isdigit())
                        
                        stored = request.session.get('temp_teachers', [])
                        for idx, row in enumerate(excel_data):
                            if idx in selected_indices_set:
                                stored.append(list(row))
                        request.session['temp_teachers'] = stored
                        temp_teachers = stored
                        temp_count = len(stored)
                elif action == 'clear':
                    request.session['temp_teachers'] = []
                    request.session.pop('temp_teacher_columns', None)
                    temp_teachers = []
                    temp_count = 0
            except Exception as e:
                error = f"Error processing Excel file: {str(e)}"
                print(f"[ERROR] {error}")

    # pagination support
    page_obj = None
    page_num = request.GET.get('page')
    all_data = request.session.get('teacher_page_data') if has_uploaded else None
    if all_data:
        from django.core.paginator import Paginator
        paginator = Paginator(all_data, 20)
        page_obj = paginator.get_page(page_num)
        excel_data = list(page_obj)

    return render(request, 'teacher_excel.html', {
        'excel_data': excel_data,
        'columns': columns,
        'error': error,
        'has_uploaded': has_uploaded,
        'temp_count': temp_count,
        'temp_teachers': temp_teachers,
        'page_obj': page_obj,
    })


def teacher_selection(request):
    """Select individual teachers from DB and add to temp set."""
    error = None
    teachers_qs = Teacher.objects.all().order_by('name')
    selected_teacher_ids = []
    filtered_count = None

    # handle actions via POST
    if request.method == 'POST' and request.POST.get('action'):
        action = request.POST.get('action')
        selected_teacher_ids = request.POST.getlist('selected_teachers')

        if action == 'add':
            if selected_teacher_ids:
                selected_teachers = Teacher.objects.filter(id__in=selected_teacher_ids)
                # persist header for DB selection
                request.session['temp_teacher_columns'] = ['ID', 'Name', 'Subject', 'Department', 'Email', 'Phone']
                stored = request.session.get('temp_teachers', [])
                for t in selected_teachers:
                    stored.append([t.id, t.name, t.subject, t.department, t.email, t.phone])
                request.session['temp_teachers'] = stored
                filtered_count = len(selected_teachers)
        elif action == 'clear':
            request.session['temp_teachers'] = []
            request.session.pop('temp_teacher_columns', None)

    teachers = list(teachers_qs)

    return render(request, 'teacher_selection.html', {
        'teachers': teachers,
        'temp_count': len(request.session.get('temp_teachers', [])),
        'error': error,
        'filtered_count': filtered_count,
    })


def teacher_details_view(request):
    """Display the temp set of selected teachers."""
    temp_teachers = request.session.get('temp_teachers', [])
    columns = request.session.get('temp_teacher_columns', ['ID', 'Name', 'Subject', 'Department', 'Email', 'Phone'])

    return render(request, 'teacher_details.html', {
        'temp_teachers': temp_teachers,
        'columns': columns,
        'temp_count': len(temp_teachers),
    })


def seating_distribution(request):
    """Display and set a single students‑per‑bench value applied to all selected classrooms."""
    temp_classrooms = request.session.get('temp_classrooms', [])
    saved = False

    # Handle POST for saving seating distribution
    if request.method == 'POST':
        seating_data = {}
        # single global value from form
        spb_value = request.POST.get('students_per_bench')
        try:
            global_spb = int(spb_value) if spb_value else 0
        except ValueError:
            global_spb = 0

        # assign to every classroom in current temp list
        for row in temp_classrooms:
            if len(row) >= 1:
                cid = str(row[0])
                seating_data[cid] = global_spb

        # Save to session
        if seating_data:
            request.session['temp_seating_distribution'] = seating_data
            request.session.modified = True
            saved = True
            # Debug logging
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Saved seating distribution (global={global_spb}): {seating_data}")
    
    # Build distribution for each classroom; use saved global value if present
    distribution = []
    saved_distribution = request.session.get('temp_seating_distribution', {})

    # determine a global value (all keys should have same number)
    global_spb = 0
    if saved_distribution:
        # take first value
        try:
            global_spb = next(iter(saved_distribution.values()))
        except StopIteration:
            global_spb = 0

    for row in temp_classrooms:
        if len(row) >= 2:
            classroom_id, classroom_name = row[0], row[1]

            # Get classroom object to retrieve bench configuration
            try:
                classroom = ClassRoom.objects.get(id=classroom_id)
                bench_rows = classroom.bench_rows
                bench_columns = classroom.bench_columns
            except ClassRoom.DoesNotExist:
                bench_rows = 6
                bench_columns = 4

            total_capacity = bench_rows * bench_columns

            distribution.append({
                'classroom_id': classroom_id,
                'classroom_name': classroom_name,
                'bench_rows': bench_rows,
                'bench_columns': bench_columns,
                'total_capacity': total_capacity,
                'students_per_bench': global_spb,
            })
    
    # determine maximum columns for informational hint
    max_columns = 0
    for c in distribution:
        if c.get('bench_columns', 0) > max_columns:
            max_columns = c['bench_columns']

    return render(request, 'seating_distribution.html', {
        'distribution': distribution,
        'total_classrooms': len(distribution),
        'saved': saved,
        'global_spb': global_spb,
        'max_columns': max_columns,
    })


def classroom_selection_index(request):
    """Landing page for classroom selection: choose Excel upload or fetch from DB."""
    return render(request, 'classroom_selection_index.html', {})


def upload_classroom_excel(request):
    """Upload and select classrooms from Excel file."""
    excel_data = None
    columns = []
    error = None
    filtered_data = None
    temp_classrooms = request.session.get('temp_classrooms', [])
    temp_count = len(temp_classrooms)
    has_uploaded = 'uploaded_classroom_file_path' in request.session

    # handle file upload
    if request.method == 'POST' and request.FILES.get('excel_file'):
        try:
            excel_file = request.FILES['excel_file']
            fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'uploads'))
            filename = fs.save(excel_file.name, excel_file)
            file_path = fs.path(filename)
            request.session['uploaded_classroom_file_path'] = file_path
            print(f"[DEBUG] Uploaded classroom file saved to: {file_path}")
            columns, excel_data = parse_excel_file(file_path)
            request.session['classroom_page_data'] = excel_data
            print(f"[DEBUG] Detected columns: {columns}")
        except Exception as e:
            error = f"Error processing Excel file: {str(e)}"
            print(f"[ERROR] {error}")
    # handle filter/add actions
    elif request.method == 'POST' and request.POST.get('action'):
        action = request.POST.get('action')
        file_path = request.session.get('uploaded_classroom_file_path')
        if file_path:
            try:
                columns, excel_data = parse_excel_file(file_path)
                request.session['classroom_page_data'] = excel_data

                if action == 'add':
                    if excel_data:
                        # preserve the column headers in session for temp view
                        request.session['temp_classroom_columns'] = columns

                        # get selected indices from POST
                        selected_indices = request.POST.getlist('selected_classrooms')
                        selected_indices_set = set(int(i) for i in selected_indices if i.isdigit())
                        
                        stored = request.session.get('temp_classrooms', [])
                        for idx, row in enumerate(excel_data):
                            if idx in selected_indices_set:
                                stored.append(list(row))
                        request.session['temp_classrooms'] = stored
                        temp_classrooms = stored
                        temp_count = len(stored)
                elif action == 'clear':
                    request.session['temp_classrooms'] = []
                    request.session.pop('temp_classroom_columns', None)
                    temp_classrooms = []
                    temp_count = 0
            except Exception as e:
                error = f"Error processing Excel file: {str(e)}"
                print(f"[ERROR] {error}")

    # pagination support
    page_obj = None
    page_num = request.GET.get('page')
    all_data = request.session.get('classroom_page_data') if has_uploaded else None
    if all_data:
        from django.core.paginator import Paginator
        paginator = Paginator(all_data, 20)
        page_obj = paginator.get_page(page_num)
        excel_data = list(page_obj)

    return render(request, 'classroom_excel.html', {
        'excel_data': excel_data,
        'columns': columns,
        'error': error,
        'has_uploaded': has_uploaded,
        'temp_count': temp_count,
        'temp_classrooms': temp_classrooms,
        'page_obj': page_obj,
    })


@login_required(login_url='login')
def console_index(request):
    """Simple landing page for console: choose Excel upload or fetch from DB."""
    return render(request, 'console_index.html', {})


def fetch_from_db(request):
    """List students from the Django DB and allow adding to temp selection."""
    error = None
    students_qs = Student.objects.all().order_by('roll_number')
    selected_departments = []
    selected_years = []
    filtered_count = None

    # we'll later convert normalized dicts into rows according to this order
    key_order = ['roll_number','name','department','year','batch_roll',
                 'admission_number','class_roll_number','sem','elective_chosen']
    header_names = ['Reg. No','Name','Department','Year','Batch Roll',
                    'Admission','Class Roll','Sem','Elective']
    # remember headers so student_details can render the same columns
    request.session['student_columns'] = header_names

    # we will compute filter choices from the normalized student list below
    departments = []
    years = []

    # helper to take a Student object and return a dict with separate
    # department/year/roll pieces when the `year` field was originally
    # stored as a compound string like "CIVIL_1_1".
    def normalize_student(s):
        dept = s.department or ''
        year_val = s.year
        batch_roll = ''
        if isinstance(year_val, str) and '_' in year_val:
            parts = year_val.split('_')
            if parts:
                dept = parts[0]
            if len(parts) > 1:
                # keep as string to avoid mixed-type sorting issues
                year_val = parts[1]
            if len(parts) > 2:
                batch_roll = parts[2]
        # always convert year to string for uniform processing
        if year_val is not None:
            year_val = str(year_val)
        return {
            'roll_number': s.roll_number,
            'name': s.name,
            'department': dept,
            'year': year_val,
            'batch_roll': batch_roll,
            'admission_number': s.admission_number,
            'class_roll_number': s.class_roll_number,
            'sem': s.sem,
            'elective_chosen': s.elective_chosen,
        }

    # normalize all records once
    all_students = [normalize_student(s) for s in students_qs]

    # master dropdown options (unchanged by filtering)
    departments = sorted({s['department'] for s in all_students if s.get('department')})
    # drop clearly bogus entries
    departments = [d for d in departments if d.lower() not in ('aa','idk','n/a','unknown','')]
    years = sorted({s['year'] for s in all_students if s.get('year') and str(s['year']).isdigit()})

    # helper to test whether a normalized record matches current filters
    def matches_record(r):
        dept_ok = not selected_departments or r['department'] in selected_departments
        year_ok = not selected_years or str(r.get('year','')) in selected_years
        return dept_ok and year_ok

    # handle actions via POST
    if request.method == 'POST' and request.POST.get('action'):
        action = request.POST.get('action')
        selected_departments = request.POST.getlist('departments')
        selected_years = request.POST.getlist('years')

        filtered = [r for r in all_students if matches_record(r)]

        if action == 'add':
            stored = request.session.get('temp_students', [])
            for r in filtered:
                # convert using same key order that we display later
                row = [r.get(k, '') for k in key_order]
                stored.append(row)
            request.session['temp_students'] = stored
            # also update the header session so student_details uses these columns
            request.session['student_columns'] = header_names
            students = filtered
            filtered_count = len(filtered)
        elif action == 'clear':
            request.session['temp_students'] = []
            request.session.pop('student_columns', None)
            students = all_students
            filtered_count = len(all_students)
        else:
            students = filtered
    else:
        students = all_students

    # keep the master department/year lists intact; do not shrink them here
    pass

    # convert normalized student dicts into rows and compute column headers
    # order corresponds to how we want them displayed
    # order columns to show roll, department, year, batch roll up front
    key_order = ['roll_number','name','department','year','batch_roll','admission_number','class_roll_number','sem','elective_chosen']
    header_names = ['Reg. No','Name','Department','Year','Batch Roll','Admission','Class Roll','Sem','Elective']
    rows = [[s.get(k,'') for k in key_order] for s in students]
    columns = header_names

    # drop empty columns (same logic as student_details)
    if rows:
        maxlen = max(len(r) for r in rows)
        columns = columns[:maxlen]
        keep_indices = [i for i in range(len(columns)) if any(i < len(r) and r[i] not in (None, "") for r in rows)]
        if len(keep_indices) != len(columns):
            columns = [columns[i] for i in keep_indices]
            rows = [[r[i] for i in keep_indices] for r in rows]

    return render(request, 'db_students.html', {
        'students': rows,
        'columns': columns,
        'departments': departments,
        'years': years,
        'selected_departments': selected_departments,
        'selected_years': selected_years,
        'temp_count': len(request.session.get('temp_students', [])),
        'error': error,
        'filtered_count': filtered_count,
    })


def arrangement_page(request):
    """Display seating arrangement results."""
    allocation_summary = request.session.get('allocation_summary', [])
    compressed_summary = request.session.get('compressed_summary', [])
    seating_matrices = request.session.get('seating_matrices', {})
    
    logger.info(f"arrangement_page: detailed={len(allocation_summary)}, compressed={len(compressed_summary)}")
    
    if not allocation_summary or not seating_matrices:
        return redirect('summary_page')
    
    # Use compressed summary for display if available, otherwise use detailed
    # Prefer compressed for cleaner display
    display_summary = compressed_summary if compressed_summary else allocation_summary
    logger.info(f"Using display_summary with {len(display_summary)} entries")
    if display_summary and len(display_summary) > 0:
        logger.debug(f"First display entry: {display_summary[0]}")
    
    # Convert matrices to readable format with formatted student info
    seating_layouts = {}
    for class_name, matrix in seating_matrices.items():
        layout = []
        for row in matrix:
            row_display = []
            for bench_cell in row:
                # bench_cell is a list of students in this bench
                bench_display = []
                for student in bench_cell:
                    # Format: Y{year}_{DEPT}_{roll} (e.g., "Y1_AI_1")
                    year = student.get('year', '')
                    dept = student.get('dept', '').upper()
                    roll = student.get('roll_no', '')
                    bench_display.append(f"{year}_{dept}_{roll}")
                
                # Join students in bench with pipe separator for horizontal display
                if bench_display:
                    row_display.append('⠀⠀|⠀⠀'.join(bench_display))
                else:
                    row_display.append("-")
            layout.append(row_display)
        seating_layouts[class_name] = layout
    
    # Group compressed summary by classroom
    classrooms_allocation = {}
    for entry in display_summary:
        class_name = entry.get('class_name', '')
        if class_name not in classrooms_allocation:
            classrooms_allocation[class_name] = []
        classrooms_allocation[class_name].append(entry)
    
    return render(request, 'arrangement.html', {
        'allocation_summary': display_summary,
        'seating_layouts': seating_layouts,
        'classrooms_allocation': classrooms_allocation,
        'total_allocations': len(allocation_summary),  # Use detailed count for total
        'total_classrooms': len(seating_matrices),
    })
