"""Document text extraction for PDF, DOCX, and TXT files with page metadata."""

from dataclasses import dataclass
from pathlib import Path

import docx
import pymupdf
from docx.oxml.ns import qn

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


@dataclass
class ExtractedPage:
    """Represents text extracted from a single page of a document."""

    filename: str
    page_number: int
    text: str


def extract_pdf_pages(file_path: Path, filename: str) -> list[ExtractedPage]:
    """Extract text page by page from a PDF file using PyMuPDF."""
    pages: list[ExtractedPage] = []
    with pymupdf.open(file_path) as doc:
        for page_number, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if text:
                pages.append(
                    ExtractedPage(
                        filename=filename,
                        page_number=page_number,
                        text=text,
                    )
                )
    return pages


def _paragraph_has_page_break(paragraph) -> bool:
    """Check whether a DOCX paragraph contains an explicit page break."""
    if paragraph.paragraph_format.page_break_before:
        return True
    for run in paragraph.runs:
        for br in run._element.findall(qn("w:br")):
            if br.get(qn("w:type")) == "page":
                return True
    return False


def extract_docx_pages(file_path: Path, filename: str) -> list[ExtractedPage]:
    """Extract text from a DOCX file, splitting on explicit page breaks when present.

    Word documents do not store fixed rendered page numbers unless explicit
    page breaks are inserted, so a document without page breaks is treated as page 1.
    """
    document = docx.Document(file_path)
    pages: list[ExtractedPage] = []
    current_lines: list[str] = []
    page_number = 1

    for paragraph in document.paragraphs:
        if _paragraph_has_page_break(paragraph) and current_lines:
            page_text = "\n".join(current_lines).strip()
            if page_text:
                pages.append(
                    ExtractedPage(
                        filename=filename,
                        page_number=page_number,
                        text=page_text,
                    )
                )
            page_number += 1
            current_lines = []

        text = paragraph.text.strip()
        if text:
            current_lines.append(text)

    # Also include text inside tables on the current page.
    for table in document.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                current_lines.append(row_text)

    final_text = "\n".join(current_lines).strip()
    if final_text:
        pages.append(
            ExtractedPage(
                filename=filename,
                page_number=page_number,
                text=final_text,
            )
        )

    return pages


def extract_txt_pages(file_path: Path, filename: str) -> list[ExtractedPage]:
    """Extract text from a TXT file, splitting on form-feed characters if present."""
    raw_text = file_path.read_text(encoding="utf-8", errors="replace")
    sections = raw_text.split("\f")
    pages: list[ExtractedPage] = []

    for page_number, section in enumerate(sections, start=1):
        text = section.strip()
        if text:
            pages.append(
                ExtractedPage(
                    filename=filename,
                    page_number=page_number,
                    text=text,
                )
            )

    return pages


def extract_text_from_file(file_path: Path, filename: str | None = None) -> list[ExtractedPage]:
    """Extract text pages from a supported document (.pdf, .docx, .txt)."""
    resolved_path = Path(file_path)
    display_name = filename or resolved_path.name
    extension = resolved_path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Unsupported file type '{extension}'. Supported types: {supported}")

    if extension == ".pdf":
        pages = extract_pdf_pages(resolved_path, display_name)
    elif extension == ".docx":
        pages = extract_docx_pages(resolved_path, display_name)
    else:
        pages = extract_txt_pages(resolved_path, display_name)

    if not pages:
        raise ValueError(f"No readable text was found in '{display_name}'.")

    return pages
