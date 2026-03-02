import openpyxl

def parse_excel_file(file_path):
    try:
        wb = openpyxl.load_workbook(file_path)
        ws = wb.active
        columns = [cell.value for cell in ws[1]]
        if not columns or any(col is None for col in columns):
            raise ValueError("Missing or invalid column headers in Excel file.")
        excel_data = []
        for row in ws.iter_rows(min_row=2, values_only=True):
            if any(row):
                excel_data.append(row)
        print(f"[DEBUG] Columns detected: {columns}")
        return columns, excel_data
    except Exception as e:
        print(f"[ERROR] Failed to parse Excel: {e}")
        raise
