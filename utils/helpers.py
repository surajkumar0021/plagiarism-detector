import docx2txt
import PyPDF2
import os

def extract_text_from_file(path):
    """Extract text from txt, pdf, or docx files with comprehensive error handling"""
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")
    
    if not os.path.isfile(path):
        raise ValueError(f"Path is not a file: {path}")
    
    ext = os.path.splitext(path)[1].lower()
    text = ""

    try:
        if ext == '.txt':
            # Try different encodings
            encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
            for encoding in encodings:
                try:
                    with open(path, 'r', encoding=encoding) as f:
                        text = f.read()
                    break
                except UnicodeDecodeError:
                    continue
            if not text:
                raise UnicodeDecodeError("Unable to decode text file with common encodings")
                
        elif ext == '.pdf':
            with open(path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                if len(reader.pages) == 0:
                    raise ValueError("PDF file appears to be empty or corrupted")
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                        
        elif ext == '.docx':
            text = docx2txt.process(path)
            if not text.strip():
                raise ValueError("DOCX file appears to be empty or contains no extractable text")
                
        else:
            raise ValueError(f"Unsupported file format: {ext}. Please use .txt, .pdf, or .docx")
            
    except PermissionError:
        raise PermissionError(f"Permission denied: {path}")
    except Exception as e:
        raise Exception(f"Error reading file {path}: {str(e)}")

    if not text.strip():
        raise ValueError(f"No text content found in file: {path}")
        
    return text.strip()