#!/usr/bin/env python3
"""Extract text from .docx file"""
import sys

try:
    from docx import Document
except ImportError:
    print("python-docx not installed. Installing...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx", "-q"])
    from docx import Document

def extract_docx_text(docx_path, output_path):
    """Extract all text from a .docx file"""
    doc = Document(docx_path)
    
    text_content = []
    
    # Extract from paragraphs
    for para in doc.paragraphs:
        if para.text.strip():
            text_content.append(para.text)
    
    # Extract from tables
    for table in doc.tables:
        for row in table.rows:
            row_text = []
            for cell in row.cells:
                if cell.text.strip():
                    row_text.append(cell.text.strip())
            if row_text:
                text_content.append(" | ".join(row_text))
    
    full_text = "\n".join(text_content)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(full_text)
    
    print(f"Extracted content saved to: {output_path}")
    print(f"Total lines: {len(text_content)}")
    return full_text

if __name__ == "__main__":
    docx_file = "/Users/as-mac-1224/Downloads/SIG-GENAI-May-2026-main/Week-3/Day-1/Lab 5.docx"
    output_file = "/Users/as-mac-1224/Documents/genai/data_pipeline/gen_ai/day11/lab5/lab5_content.txt"
    
    text = extract_docx_text(docx_file, output_file)
    print("\n--- CONTENT PREVIEW ---")
    print(text[:3000])
