import os
from pypdf import PdfReader
from docx import Document

class ResumeParserError(Exception):
    """Custom exception for resume parsing errors."""
    pass

def extract_text(file_path: str) -> str:
    """
    Extracts text from a given file path supporting PDF and DOCX.
    
    Args:
        file_path (str): Absolute path to the file.
        
    Returns:
        str: Extracted and cleaned text.
        
    Raises:
        ResumeParserError: If the file format is unsupported or text extraction fails.
    """
    if not os.path.exists(file_path):
        raise ResumeParserError(f"File not found: {file_path}")
        
    ext = os.path.splitext(file_path)[1].lower()
    
    try:
        if ext == ".pdf":
            return _extract_pdf(file_path)
        elif ext == ".docx":
            return _extract_docx(file_path)
        else:
            raise ResumeParserError(f"Unsupported file format '{ext}'. Only PDF and DOCX files are supported.")
    except Exception as e:
        if isinstance(e, ResumeParserError):
            raise e
        raise ResumeParserError(f"Failed to extract text from {os.path.basename(file_path)}: {str(e)}")

def _extract_pdf(file_path: str) -> str:
    """Extracts text from a PDF file using pypdf."""
    try:
        reader = PdfReader(file_path)
        text_content = []
        
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_content.append(page_text.strip())
                
        full_text = "\n".join(text_content).strip()
        if not full_text:
            raise ResumeParserError("No selectable text found in the PDF. Scanned or image-only PDFs are not supported.")
            
        return full_text
    except Exception as e:
        if isinstance(e, ResumeParserError):
            raise e
        raise ResumeParserError(f"PDF parsing failed: {str(e)}")

def _extract_docx(file_path: str) -> str:
    """Extracts text from a DOCX file using python-docx."""
    try:
        doc = Document(file_path)
        text_content = []
        
        # 1. Extract from standard paragraphs
        for para in doc.paragraphs:
            val = para.text.strip()
            if val:
                text_content.append(val)
                
        # 2. Extract from tables (common in resume templates)
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    # Deduplicate merged cell content in the same row
                    if cell_text and (not row_text or row_text[-1] != cell_text):
                        row_text.append(cell_text)
                if row_text:
                    text_content.append(" | ".join(row_text))
                    
        full_text = "\n".join(text_content).strip()
        if not full_text:
            raise ResumeParserError("No text content found in the Word document.")
            
        return full_text
    except Exception as e:
        if isinstance(e, ResumeParserError):
            raise e
        raise ResumeParserError(f"DOCX parsing failed: {str(e)}")
