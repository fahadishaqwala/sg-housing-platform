import os
from pathlib import Path
from PyPDF2 import PdfReader

class PDFLoader:
    def __init__(self, pdf_dir: str = "data/regulations"):
        self.pdf_dir = pdf_dir
    
    def load_pdfs(self) -> dict:
        """Load all PDFs from directory."""
        documents = {}
        for pdf_file in Path(self.pdf_dir).glob("*.pdf"):
            try:
                text = self._extract_text(pdf_file)
                documents[pdf_file.name] = text
            except Exception as e:
                print(f"Error loading {pdf_file.name}: {e}")
        return documents
    
    def _extract_text(self, pdf_path) -> str:
        """Extract text from PDF."""
        text = []
        reader = PdfReader(pdf_path)
        for page in reader.pages:
            text.append(page.extract_text())
        return "\n".join(text)

pdf_loader = PDFLoader()
