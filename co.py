# convert sqlite3 to exel

import sqlite3
import pandas as pd 
def sqlite_to_excel(sqlite_file, excel_file):
    # Connect to the SQLite database
    conn = sqlite3.connect(sqlite_file)
    
    # Get the list of tables in the database
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    
    # Create a Pandas Excel writer using XlsxWriter as the engine
    with pd.ExcelWriter(excel_file, engine='xlsxwriter') as writer:
       
            table_name = 'seating_app_classroom'  # Extract table name from tuple
            # Read the table into a DataFrame
            df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
            # Write the DataFrame to a sheet in the Excel file
            df.to_excel(writer, sheet_name=table_name, index=False)
    
    # Close the database connection
    conn.close()

if __name__ == "__main__":
    sqlite_file = 'db.sqlite3'  # Path to your SQLite database file
    excel_file = 'class.xlsx'   # Desired output Excel file name
    sqlite_to_excel(sqlite_file, excel_file)    