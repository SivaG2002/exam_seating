"""
PDF Generation for Exam Seating Arrangements

Generates:
1. Allocation Summary PDF - table of class allocations
2. Seating Layout PDF - visual seating matrices for each classroom
"""

import logging
from typing import List, Dict
from io import BytesIO
from datetime import datetime

from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT

logger = logging.getLogger(__name__)


class PDFGenerator:
    """Generates allocation and seating PDFs."""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_styles()
    
    def _setup_styles(self):
        """Setup custom paragraph styles."""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#003366'),
            spaceAfter=12,
            alignment=TA_CENTER
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=12,
            textColor=colors.HexColor('#003366'),
            spaceAfter=10
        ))
    
    def generate_allocation_pdf(
        self,
        allocation_summary: List[Dict],
        filename: str = None
    ) -> BytesIO:
        """
        Generate allocation summary PDF.
        
        Args:
            allocation_summary: List of dict with class_name, dept, year, sem, elective, roll_range, count
            filename: Output filename (optional, returns BytesIO if None)
        
        Returns:
            BytesIO object or writes to filename
        """
        doc = SimpleDocTemplate(
            filename or "allocation_summary.pdf",
            pagesize=A4,
            rightMargin=0.5*inch,
            leftMargin=0.5*inch
        )
        
        story = []
        
        # Title
        title = Paragraph(
            "Exam Seating - Allocation Summary",
            self.styles['CustomTitle']
        )
        story.append(title)
        story.append(Spacer(1, 0.3*inch))
        
        # Metadata
        generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        meta = Paragraph(
            f"<font size=10>Generated: {generated}</font>",
            self.styles['Normal']
        )
        story.append(meta)
        story.append(Spacer(1, 0.2*inch))
        
        # Build table data
        table_data = [['Class', 'Department', 'Year', 'Roll Range', 'Count']]
        
        for entry in allocation_summary:
            table_data.append([
                entry.get('class_name', ''),
                entry.get('dept', ''),
                str(entry.get('year', '')),
                entry.get('roll_range', ''),
                str(entry.get('count', ''))
            ])
        
        # Create table
        table = Table(table_data, colWidths=[1.5*inch, 1*inch, 0.6*inch, 1.5*inch, 0.6*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        
        story.append(table)
        
        # Build PDF
        if filename:
            doc.build(story)
            logger.info(f"Allocation PDF generated: {filename}")
            return filename
        else:
            buffer = BytesIO()
            doc_buffer = SimpleDocTemplate(buffer, pagesize=A4)
            doc_buffer.build(story)
            buffer.seek(0)
            logger.info("Allocation PDF generated to BytesIO")
            return buffer
    
    def generate_seating_pdf(
        self,
        seating_matrices: Dict[str, List[List]],
        filename: str = None
    ) -> BytesIO:
        """
        Generate seating layout PDF with visual matrices.
        
        Args:
            seating_matrices: Dict of {class_name: [[[student_dict]], ...]} 
                              where each cell [row][col] is a list of students
            filename: Output filename (optional)
        
        Returns:
            BytesIO object or writes to filename
        """
        doc = SimpleDocTemplate(
            filename or "seating_layout.pdf",
            pagesize=A4,
            rightMargin=0.5*inch,
            leftMargin=0.5*inch
        )
        
        story = []
        
        # Title
        title = Paragraph(
            "Exam Seating - Layout",
            self.styles['CustomTitle']
        )
        story.append(title)
        story.append(Spacer(1, 0.2*inch))
        
        # Generate layout for each classroom
        for class_name, matrix in seating_matrices.items():
            # Class heading
            class_heading = Paragraph(
                f"<b>{class_name}</b>",
                self.styles['CustomHeading']
            )
            story.append(class_heading)
            
            # Build seating table
            table_data = []
            for row in matrix:
                row_data = []
                for bench_cell in row:
                    # bench_cell is now a list of students
                    if not bench_cell:
                        cell_text = "-"
                    else:
                        cell_lines = []
                        for student in bench_cell:
                            year = student.get('year', '')
                            dept = student.get('dept', '').lower()
                            roll = student.get('roll_no', '')
                            cell_lines.append(f"{year}_{dept}_{roll}")
                        # Join horizontally (left-right) with space separator
                        cell_text = ' | '.join(cell_lines)
                    
                    row_data.append(cell_text)
                
                table_data.append(row_data)
            
            # Create table with fixed column widths
            col_count = len(matrix[0]) if matrix else 1
            col_width = 0.9 * inch
            seating_table = Table(table_data, colWidths=[col_width] * col_count)
            seating_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.lightblue])
            ]))
            
            story.append(seating_table)
            story.append(Spacer(1, 0.3*inch))
            
            # Page break between classrooms (except last)
            if class_name != list(seating_matrices.keys())[-1]:
                story.append(PageBreak())
        
        # Build PDF
        if filename:
            doc.build(story)
            logger.info(f"Seating PDF generated: {filename}")
            return filename
        else:
            buffer = BytesIO()
            doc_buffer = SimpleDocTemplate(buffer, pagesize=A4)
            doc_buffer.build(story)
            buffer.seek(0)
            logger.info("Seating PDF generated to BytesIO")
            return buffer
    
    def generate_both_pdfs(
        self,
        allocation_summary: List[Dict],
        seating_matrices: Dict[str, List[List]],
        allocation_filename: str = None,
        seating_filename: str = None
    ) -> tuple:
        """
        Generate both PDFs.
        
        Returns:
            (allocation_pdf, seating_pdf)
        """
        alloc_pdf = self.generate_allocation_pdf(allocation_summary, allocation_filename)
        seating_pdf = self.generate_seating_pdf(seating_matrices, seating_filename)
        
        return alloc_pdf, seating_pdf


def generate_allocation_pdf(
    allocation_summary: List[Dict],
    filename: str = None
) -> BytesIO:
    """Public API for allocation PDF generation."""
    generator = PDFGenerator()
    return generator.generate_allocation_pdf(allocation_summary, filename)


def generate_seating_pdf(
    seating_matrices: Dict[str, List[List]],
    filename: str = None
) -> BytesIO:
    """Public API for seating layout PDF generation."""
    generator = PDFGenerator()
    return generator.generate_seating_pdf(seating_matrices, filename)
