from io import BytesIO

import pytest
from docx import Document
from pypdf import PdfWriter

from app.services.document_extractor import (
    DocumentExtractor,
    DocumentExtractionError,
    MAX_FILE_SIZE,
)


@pytest.fixture
def extractor():
    return DocumentExtractor()


def test_extract_txt(extractor):
    result = extractor.extract(
        "proposal.txt",
        "Weekly deliveries and consistent quality.".encode("utf-8"),
    )

    assert result["filename"] == "proposal.txt"
    assert result["file_type"] == "txt"
    assert "Weekly deliveries" in result["text"]
    assert result["pages"] == []


def test_extract_docx_paragraphs_and_tables(extractor):
    document = Document()
    document.add_paragraph("Supplier proposal")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Product"
    table.cell(0, 1).text = "Price"

    buffer = BytesIO()
    document.save(buffer)

    result = extractor.extract("proposal.docx", buffer.getvalue())

    assert result["file_type"] == "docx"
    assert "Supplier proposal" in result["text"]
    assert "Product | Price" in result["text"]


def test_reject_invalid_pdf(extractor):
    with pytest.raises(DocumentExtractionError):
        extractor.extract("proposal.pdf", b"not a valid PDF")


def test_reject_unsupported_extension(extractor):
    with pytest.raises(DocumentExtractionError):
        extractor.extract("proposal.exe", b"sample content")


def test_reject_empty_file(extractor):
    with pytest.raises(DocumentExtractionError):
        extractor.extract("proposal.txt", b"")


def test_reject_oversized_file(extractor):
    oversized_content = b"a" * (MAX_FILE_SIZE + 1)

    with pytest.raises(DocumentExtractionError):
        extractor.extract("proposal.txt", oversized_content)


def test_reject_invalid_txt_encoding(extractor):
    with pytest.raises(DocumentExtractionError):
        extractor.extract("proposal.txt", b"\xff\xfe\xfa")


def test_reject_empty_txt(extractor):
    with pytest.raises(DocumentExtractionError):
        extractor.extract("proposal.txt", b"   ")


def create_test_pdf():
    content = b"BT /F1 12 Tf 72 720 Td (Supplier proposal) Tj ET"

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        (
            f"<< /Length {len(content)} >>\nstream\n".encode()
            + content
            + b"\nendstream"
        ),
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]

    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode())
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    pdf.extend(b"0000000000 65535 f \n")

    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())

    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF"
        ).encode()
    )

    return bytes(pdf)


def test_extract_pdf_text_and_page_numbers(extractor):
    result = extractor.extract(
        "proposal.pdf",
        create_test_pdf(),
    )

    assert result["filename"] == "proposal.pdf"
    assert result["file_type"] == "pdf"
    assert "Supplier proposal" in result["text"]
    assert len(result["pages"]) == 1
    assert result["pages"][0]["page_number"] == 1
    assert "Supplier proposal" in result["pages"][0]["text"]
