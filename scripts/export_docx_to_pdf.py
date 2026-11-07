"""Export paper/main.docx to paper/main.pdf using Microsoft Word COM automation."""

import win32com.client
import os
import time

def export_to_pdf(docx_path, pdf_path):
    abs_docx = os.path.abspath(docx_path)
    abs_pdf = os.path.abspath(pdf_path)
    
    print(f"Opening Word to convert {abs_docx} -> {abs_pdf}...")
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    
    try:
        doc = word.Documents.Open(abs_docx)
        time.sleep(1)
        # 17 = wdExportFormatPDF, 0 = wdExportOptimizeForPrint (high fidelity, lossless images)
        doc.ExportAsFixedFormat(abs_pdf, 17, False, 0)
        doc.Close(SaveChanges=False)
        print("Conversion successful!")
    finally:
        word.Quit()
        
    print(f"PDF generated: {abs_pdf} (Size: {os.path.getsize(abs_pdf)} bytes)")

if __name__ == '__main__':
    export_to_pdf('paper/main.docx', 'paper/main.pdf')

