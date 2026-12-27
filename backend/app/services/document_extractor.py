from pathlib import Path
from zipfile import BadZipFile, ZipFile, is_zipfile

from io import BytesIO

from docx import Document
from pypdf import PdfReader


MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_EXTRACTED_CHARACTERS = 1_000_000
MAX_PDF_PAGES = 200
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class DocumentExtractionError(ValueError):
    """Raised when a document cannot be safely extracted."""


class DocumentExtractor:
    def extract(self, filename: str, content: bytes) -> dict:
        if not filename or not filename.strip():
            raise DocumentExtractionError("A filename is required.")

        extension = Path(filename).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise DocumentExtractionError(
                "Unsupported file type. Upload PDF, DOCX, or TXT."
            )

        if not content:
            raise DocumentExtractionError("The uploaded file is empty.")

        if len(content) > MAX_FILE_SIZE:
            raise DocumentExtractionError(
                "The file exceeds the 10 MB upload limit."
            )

        if extension == ".txt":
            return self._extract_txt(filename, content)

        if extension == ".pdf":
            if not content.startswith(b"%PDF-"):
                raise DocumentExtractionError(
                    "The uploaded file does not have a valid PDF signature."
                )
            return self._extract_pdf(filename, content)

        return self._extract_docx(filename, content)

    def _check_text_length(self, text: str) -> None:
        if len(text) > MAX_EXTRACTED_CHARACTERS:
            raise DocumentExtractionError(
                "The extracted document exceeds the text limit."
            )

    def _extract_txt(self, filename: str, content: bytes) -> dict:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise DocumentExtractionError(
                "TXT files must use UTF-8 encoding."
            ) from exc

        if "\x00" in text:
            raise DocumentExtractionError(
                "The TXT file contains binary data."
            )

        self._check_text_length(text)

        if not text.strip():
            raise DocumentExtractionError("The document contains no text.")

        return {
            "filename": filename,
            "file_type": "txt",
            "text": text,
            "pages": [],
        }

    def _extract_pdf(self, filename: str, content: bytes) -> dict:
        try:
            reader = PdfReader(BytesIO(content), strict=True)

            if reader.is_encrypted:
                raise DocumentExtractionError(
                    "Password-protected PDFs are not supported."
                )

            if len(reader.pages) > MAX_PDF_PAGES:
                raise DocumentExtractionError(
                    "The PDF exceeds the 200-page limit."
                )

            pages = []
            text_parts = []

            for page_number, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text() or ""

                pages.append({
                    "page_number": page_number,
                    "text": page_text,
                })

                text_parts.append(
                    f"[Page {page_number}]\n{page_text}"
                )

            text = "\n\n".join(text_parts)
            self._check_text_length(text)

            if not text.strip():
                raise DocumentExtractionError(
                    "No extractable text was found in the PDF."
                )

            return {
                "filename": filename,
                "file_type": "pdf",
                "text": text,
                "pages": pages,
            }

        except DocumentExtractionError:
            raise
        except Exception as exc:
            raise DocumentExtractionError(
                "The PDF could not be read. Check that it is a valid PDF."
            ) from exc

    def _extract_docx(self, filename: str, content: bytes) -> dict:
        try:
            if not is_zipfile(BytesIO(content)):
                raise DocumentExtractionError(
                    "The uploaded file is not a valid DOCX archive."
                )

            with ZipFile(BytesIO(content)) as archive:
                entries = archive.infolist()

                if len(entries) > 1000:
                    raise DocumentExtractionError(
                        "The Word document contains too many archive entries."
                    )

                total_uncompressed = sum(
                    entry.file_size for entry in entries
                )

                if total_uncompressed > 50 * 1024 * 1024:
                    raise DocumentExtractionError(
                        "The Word document expands beyond the allowed size."
                    )

                if "word/document.xml" not in archive.namelist():
                    raise DocumentExtractionError(
                        "The file is not a valid DOCX document."
                    )

            document = Document(BytesIO(content))

            parts = []

            for paragraph in document.paragraphs:
                if paragraph.text.strip():
                    parts.append(paragraph.text)

            for table_index, table in enumerate(document.tables, start=1):
                parts.append(f"[Table {table_index}]")

                for row in table.rows:
                    cells = [
                        cell.text.replace("\n", " ").strip()
                        for cell in row.cells
                    ]
                    parts.append(" | ".join(cells))

            text = "\n".join(parts)
            self._check_text_length(text)

            if not text.strip():
                raise DocumentExtractionError(
                    "No extractable text was found in the DOCX."
                )

            return {
                "filename": filename,
                "file_type": "docx",
                "text": text,
                "pages": [],
            }

        except DocumentExtractionError:
            raise
        except Exception as exc:
            raise DocumentExtractionError(
                "The Word document could not be read. Check that it is a valid DOCX."
            ) from exc
