import logging
from django.shortcuts import render, redirect
from django.http import FileResponse, JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from seating_app.models import Student, ClassRoom
from utils.seating_allocator import generate_seating
from utils.pdf_generator import PDFGenerator
import tempfile
import os

logger = logging.getLogger(__name__)


def prepare_students_for_allocation(student_records):
    
    students = []
    for s in student_records:
        # Extract just the department part (before underscore if present)
        # Department field may contain "CIVIL_mechanics" -> extract "CIVIL"
        dept_raw = s.department if s.department else ''
        dept = dept_raw.split('_')[0].lower() if dept_raw else ''
        
        students.append({
            'id': str(s.id),
            'name': s.name,
            'dept': dept,
            'year': s.year or 0,
            'sem': s.sem or 0,
            'elective': s.elective_chosen or '',
            'roll_no': s.class_roll_number or 0
        })
    return students


def prepare_classrooms_for_allocation(classroom_records):
    """
    Transform classroom DB records to allocation format.
    
    Args:
        classroom_records: List of ClassRoom objects
    
    Returns:
        List of dicts with class_name, rows, cols
    """
    classrooms = []
    for c in classroom_records:
        classrooms.append({
            'class_name': c.name,
            'rows': c.bench_rows,
            'cols': c.bench_columns
        })
    return classrooms


def compress_allocation_summary(allocation_summary):
    """
    Convert detailed allocation summary to compressed format showing roll ranges.
    
    Input: List of {year, dept, roll_no, class_name}
    Output: List of {year, dept, roll_range, class_name}
    
    Example: Groups of [1, 2, 3, 5, 6, 7] becomes "1-3, 5-7"
    """
    from collections import defaultdict
    
    # Group by (year, dept, class_name)
    groups = defaultdict(list)
    for alloc in allocation_summary:
        key = (alloc['year'], alloc['dept'], alloc['class_name'])
        try:
            roll_no = int(alloc['roll_no']) if alloc['roll_no'] else 0
            if roll_no > 0:  # Only add valid roll numbers
                groups[key].append(roll_no)
        except (ValueError, TypeError):
            pass
    
    # Compress rolls into ranges
    compressed = []
    for (year, dept, class_name), rolls in sorted(groups.items()):
        rolls = sorted(set(rolls))  # Remove duplicates and sort
        
        # Create range string (e.g., "1-10, 15, 20-25")
        ranges = []
        if rolls:
            start = rolls[0]                                                                                                                
            end = rolls[0]
            
            for roll in rolls[1:]:
                if roll == end + 1:
                    end = roll
                else:
                    # Close current range
                    if start == end:
                        ranges.append(str(start))
                    else:
                        ranges.append(f"{start}-{end}")
                    start = roll
                    end = roll
            
            # Close final range
            if start == end:
                ranges.append(str(start))
            else:
                ranges.append(f"{start}-{end}")
        
        roll_range_str = ", ".join(ranges) if ranges else "N/A"
        
        compressed.append({
            'year': year,
            'dept': dept,
            'roll_range': roll_range_str,
            'class_name': class_name,
            'count': len(rolls)
        })
    
    return compressed


@require_http_methods(["POST"])
def run_seating_allocation(request):
    """
    API endpoint to run seating allocation.
    
    Uses only selected students and classrooms from session.
    Returns JSON with status and results.
    """
    try:
        # Get filtered selections from session
        temp_students = request.session.get('temp_students', [])
        temp_classrooms = request.session.get('temp_classrooms', [])
        seating_distribution = request.session.get('temp_seating_distribution', {})
        
        if not temp_students:
            return JsonResponse({'error': 'No students selected'}, status=400)
        
        if not temp_classrooms:
            return JsonResponse({'error': 'No classrooms selected'}, status=400)
        
        # Convert session data to allocation format
        students = []
        for s in temp_students:
            # Extract dept, handling both tuple/list and dict formats
            if isinstance(s, (list, tuple)):
                dept_raw = s[2] if len(s) > 2 else ''
            else:
                dept_raw = s.get('dept', '')
            
            # Extract just the department part (before underscore if present) and lowercase
            # Department field may contain "CIVIL_mechanics" -> extract "civil"
            dept = dept_raw.split('_')[0].lower() if dept_raw else ''
            
            students.append({
    'id': str(s[0]) if isinstance(s, (list, tuple)) else str(s.get('id', '')),
    'name': s[1] if isinstance(s, (list, tuple)) else s.get('name', ''),
    'dept': dept,
    'year': s[3] if isinstance(s, (list, tuple)) else s.get('year', 0),
    'sem': s[4] if isinstance(s, (list, tuple)) else s.get('sem', 0),
    'elective': s[5] if isinstance(s, (list, tuple)) else s.get('elective', ''),
    'roll_no': s[6] if isinstance(s, (list, tuple)) else s.get('roll_no', 0)
})
        
        # Get classroom IDs from temp selection
        classroom_ids = [c[0] for c in temp_classrooms if isinstance(c, (list, tuple))]
        classrooms_qs = ClassRoom.objects.filter(id__in=classroom_ids)
        
        classrooms = []
        total_capacity = 0
        
        logger.info(f"Seating distribution from session: {seating_distribution}")
        logger.info(f"Seating distribution keys: {list(seating_distribution.keys())}")
        
        # Check if seating distribution is empty
        if not seating_distribution or all(v == 0 for v in seating_distribution.values()):
            raise ValueError(
                "Seating distribution not configured. Please go back and set students per bench for each classroom."
            )
        
        for c in classrooms_qs:
            # Get students_per_bench from seating distribution
            # Try multiple key formats
            students_per_bench = seating_distribution.get(str(c.id), None)
            if students_per_bench is None:
                students_per_bench = seating_distribution.get(int(c.id), None)
            
            # Check if value was set for this classroom
            if students_per_bench is None or students_per_bench == 0:
                raise ValueError(
                    f"Classroom '{c.name}' has no students per bench configured. "
                    f"Please set a value and save the seating distribution."
                )
            
            try:
                students_per_bench = int(students_per_bench)
            except (ValueError, TypeError):
                raise ValueError(f"Invalid students per bench value for {c.name}: {students_per_bench}")
            
            total_benches = c.bench_rows * c.bench_columns
            capacity = total_benches * students_per_bench
            
            logger.info(
                f"Classroom {c.name}: {c.bench_rows}x{c.bench_columns}={total_benches} benches × "
                f"{students_per_bench} students/bench = {capacity} capacity"
            )
            
            classrooms.append({
                'class_name': c.name,
                'rows': c.bench_rows,
                'cols': c.bench_columns,
                'students_per_bench': students_per_bench
            })
            total_capacity += capacity
        
        logger.info(f"Total capacity: {total_capacity}, Total students: {len(students)}")
        
        # Validate capacity
        if len(students) > total_capacity:
            raise ValueError(
                f"Not enough capacity: {len(students)} students, {total_capacity} capacity. "
                f"Please increase students per bench on the seating distribution page."
            )
        
        logger.info(f"Running allocation: {len(students)} selected students, {len(classrooms)} selected classrooms")
        
        # Run allocation
        allocation_summary, seating_matrices = generate_seating(students, classrooms)
        
        logger.info(f"Allocation complete: {len(allocation_summary)} entries")
        
        # Compress allocation summary for display
        try:
            compressed_summary = compress_allocation_summary(allocation_summary)
            logger.info(f"Compressed to: {len(compressed_summary)} entries")
            if compressed_summary:
                logger.debug(f"First compressed entry: {compressed_summary[0]}")
        except Exception as e:
            logger.error(f"Compression failed: {str(e)}", exc_info=True)
            compressed_summary = allocation_summary  # Fallback to detailed
        
        # Convert seating matrices to session-safe format
        # Now each cell [row][col] is a list of students per bench
        safe_matrices = {}
        for class_name, matrix in seating_matrices.items():
            safe_matrix = []
            for row in matrix:
                safe_row = []
                for bench_cell in row:
                    # bench_cell is a list of students in this bench
                    safe_bench = []
                    for student in bench_cell:
                        safe_bench.append({
                            'id': student.get('id', ''),
                            'name': student.get('name', ''),
                            'dept': student.get('dept', ''),
                            'year': student.get('year', 0),
                            'sem': student.get('sem', 0),
                            'elective': student.get('elective', ''),
                            'roll_no': student.get('roll_no', 0)
                        })
                    safe_row.append(safe_bench)
                safe_matrix.append(safe_row)
            safe_matrices[class_name] = safe_matrix
        
        # Store in session for download
        request.session['allocation_summary'] = allocation_summary
        request.session['compressed_summary'] = compressed_summary
        request.session['seating_matrices'] = safe_matrices
        request.session.modified = True
        
        return JsonResponse({
            'status': 'success',
            'summary_entries': len(compressed_summary),
            'classrooms_filled': len(seating_matrices)
        })
    
    except ValueError as e:
        logger.error(f"Allocation error: {str(e)}")
        return JsonResponse({'error': str(e)}, status=400)
    except Exception as e:
        logger.exception("Unexpected error during allocation")
        return JsonResponse({'error': 'Internal server error'}, status=500)


@require_http_methods(["GET"])
def download_allocation_pdf(request):
    """Download allocation summary PDF."""
    try:
        # Use compressed summary for PDF (not detailed allocation_summary)
        compressed_summary = request.session.get('compressed_summary', [])
        allocation_summary = request.session.get('allocation_summary', [])
        
        # Prefer compressed format, fall back to detailed if needed
        pdf_data = compressed_summary if compressed_summary else allocation_summary
        
        if not pdf_data:
            messages.error(request, "No allocation data. Run algorithm first.")
            return redirect('summary_page')
        
        # Generate PDF to temp file
        tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
        tmp_path = tmp_file.name
        tmp_file.close()
        
        try:
            pdf_gen = PDFGenerator()
            pdf_gen.generate_allocation_pdf(pdf_data, tmp_path)
            
            # Read file content into memory
            with open(tmp_path, 'rb') as f:
                pdf_content = f.read()
            
            # Create response with file content (not file handle)
            response = HttpResponse(pdf_content, content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; filename="allocation_summary.pdf"'
            return response
        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    
    except Exception as e:
        logger.exception("Error generating PDF")
        messages.error(request, "Error generating PDF")
        return redirect('summary_page')


@require_http_methods(["GET"])
def download_seating_pdf(request):
    """Download seating layout PDF."""
    try:
        seating_matrices = request.session.get('seating_matrices', {})
        
        if not seating_matrices:
            messages.error(request, "No seating data. Run algorithm first.")
            return redirect('summary_page')
        
        # Generate PDF to temp file
        tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
        tmp_path = tmp_file.name
        tmp_file.close()
        
        try:
            pdf_gen = PDFGenerator()
            pdf_gen.generate_seating_pdf(seating_matrices, tmp_path)
            
            # Read file content into memory
            with open(tmp_path, 'rb') as f:
                pdf_content = f.read()
            
            # Create response with file content (not file handle)
            response = HttpResponse(pdf_content, content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; filename="seating_layout.pdf"'
            return response
        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    
    except Exception as e:
        logger.exception("Error generating PDF")
        messages.error(request, "Error generating PDF")
        return redirect('summary_page')
