"""
Attachment validation and text extraction for IRABRAIN.

Supported:
  - Documents : PDF, DOCX, XLSX/XLSM, PPTX
  - Text/data : TXT, MD, CSV, TSV, JSON, JSONL, XML, YAML, TOML, INI, LOG, ...
  - Code      : PY, JS, TS, JSX, TSX, HTML, CSS, SQL, JAVA, C/C++, GO, ...
  - Images    : PNG, JPG/JPEG, WEBP, GIF (validated, metadata only)

Design rules:
  * Files are processed in memory (no temp files, no path tricks).
  * Everything a user can fix raises AttachmentReadError (safe to show).
  * Extracted text is capped so one big file cannot blow up LLM cost/latency.
  * Zip-based formats are checked for zip bombs before they are parsed.
"""

import base64
import binascii
import codecs
import io
import logging
import zipfile
from pathlib import Path
from typing import Any

from PIL import Image, UnidentifiedImageError

logger = logging.getLogger(__name__)


class AttachmentReadError(ValueError):
    """A problem with the user's file. The message is safe to show to the user.

    Subclasses ValueError so existing `except ValueError` handlers keep working.
    """


class AttachmentProcessor:
    """
    Validates supported attachments and extracts their content
    without coupling file handling to the LLM provider.
    """

    # ------------------------------------------------------------------
    # LIMITS
    # ------------------------------------------------------------------

    MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
    MAX_PASTED_TEXT_BYTES = 1 * 1024 * 1024

    # Max characters of extracted text handed to the model per attachment.
    MAX_EXTRACTED_CHARS = 120_000

    MAX_PDF_PAGES = 300
    MAX_XLSX_SHEETS = 20
    MAX_XLSX_ROWS_PER_SHEET = 2_000
    MAX_XLSX_COLUMNS = 50
    MAX_PPTX_SLIDES = 200

    MAX_ZIP_ENTRIES = 5_000
    MAX_ZIP_UNCOMPRESSED_BYTES = 150 * 1024 * 1024

    MAX_IMAGE_PIXELS = 50_000_000

    # ------------------------------------------------------------------
    # SUPPORTED TYPES
    # ------------------------------------------------------------------

    TEXT_EXTENSIONS = {
        ".txt", ".md", ".markdown", ".csv", ".tsv", ".json", ".jsonl",
        ".xml", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".log",
        ".rst", ".tex",
    }

    CODE_EXTENSIONS = {
        ".py", ".js", ".mjs", ".ts", ".jsx", ".tsx", ".html", ".htm",
        ".css", ".scss", ".sql", ".sh", ".bat", ".ps1", ".java", ".kt",
        ".c", ".h", ".cpp", ".hpp", ".cs", ".go", ".rs", ".rb", ".php",
        ".swift", ".r", ".dart", ".vue", ".svelte",
    }

    # Kept for backward compatibility with older code.
    SUPPORTED_TEXT_EXTENSIONS = TEXT_EXTENSIONS | CODE_EXTENSIONS
    SUPPORTED_DOCUMENT_EXTENSIONS = {
        ".pdf", ".docx", ".xlsx", ".xlsm", ".pptx",
    }
    SUPPORTED_IMAGE_EXTENSIONS = {
        ".png", ".jpg", ".jpeg", ".webp", ".gif",
    }

    SUPPORTED_EXTENSIONS = (
        SUPPORTED_TEXT_EXTENSIONS
        | SUPPORTED_DOCUMENT_EXTENSIONS
        | SUPPORTED_IMAGE_EXTENSIONS
    )

    ALLOWED_IMAGE_FORMATS = {"PNG", "JPEG", "WEBP", "GIF"}

    UNSUPPORTED_HINTS = {
        ".doc": "Old Word (.doc) files aren't supported. Please save it as DOCX or PDF.",
        ".xls": "Old Excel (.xls) files aren't supported. Please save it as XLSX or CSV.",
        ".ppt": "Old PowerPoint (.ppt) files aren't supported. Please save it as PPTX or PDF.",
        ".odt": "OpenDocument files aren't supported yet. Please export it as DOCX or PDF.",
        ".ods": "OpenDocument files aren't supported yet. Please export it as XLSX or CSV.",
        ".odp": "OpenDocument files aren't supported yet. Please export it as PPTX or PDF.",
        ".rtf": "RTF files aren't supported yet. Please save it as DOCX or PDF.",
        ".pages": "Apple Pages files aren't supported. Please export it as PDF or DOCX.",
        ".heic": "HEIC photos aren't supported yet. Please convert the photo to JPG or PNG.",
    }

    # ==================================================================
    # PUBLIC API
    # ==================================================================

    def process_file(self, file_path: str | Path) -> dict[str, Any]:
        """Process a file that already exists on disk."""
        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError("Attachment file was not found.")

        if path.stat().st_size > self.MAX_ATTACHMENT_BYTES:
            raise AttachmentReadError(
                "Attachment exceeds the 10 MiB file-size limit."
            )

        return self.process_bytes(path.name, path.read_bytes())

    def process_bytes(self, name: str, data: bytes) -> dict[str, Any]:
        """Process an in-memory file. `name` decides the file type."""
        if not data:
            raise AttachmentReadError("The uploaded file is empty.")

        if len(data) > self.MAX_ATTACHMENT_BYTES:
            raise AttachmentReadError(
                "Attachment exceeds the 10 MiB file-size limit."
            )

        extension = Path(name).suffix.lower()

        if extension in self.SUPPORTED_TEXT_EXTENSIONS:
            return self._process_text_file(name, extension, data)

        if extension == ".pdf":
            return self._process_pdf(name, data)

        if extension == ".docx":
            return self._process_docx(name, data)

        if extension in {".xlsx", ".xlsm"}:
            return self._process_xlsx(name, extension, data)

        if extension == ".pptx":
            return self._process_pptx(name, data)

        if extension in self.SUPPORTED_IMAGE_EXTENSIONS:
            return self._process_image(name, extension, data)
        

        return self._unsupported(name, extension)

    def process_text(self, text: str) -> dict[str, Any]:
        if not isinstance(text, str):
            raise AttachmentReadError("Pasted content must be text.")

        if len(text.encode("utf-8", errors="ignore")) > self.MAX_PASTED_TEXT_BYTES:
            raise AttachmentReadError("Pasted text exceeds the 1 MiB size limit.")

        content, meta = self._clip(text)

        return {
            "type": "pasted_text",
            "name": None,
            "extension": None,
            "content": content,
            "status": "processed",
            **meta,
        }

    def process_attachment(
        self,
        attachment: dict[str, Any],
    ) -> dict[str, Any]:

        if not isinstance(attachment, dict):
            raise AttachmentReadError("Invalid attachment.")

        attachment_type = attachment.get("type")

        # Pasted text.
        if attachment_type == "pasted_text":
            return self.process_text(attachment.get("content", ""))

        # Uploaded files.
        if attachment_type == "file_upload":
            safe_name = self._safe_filename(attachment.get("name"))

            data = attachment.get("data")

            if not isinstance(data, str) or not data:
                raise AttachmentReadError("No valid file data was received.")

            # Accept raw Base64 or a data URL.
            if data.startswith("data:"):
                header, separator, encoded_data = data.partition(",")

                if not separator or ";base64" not in header.lower():
                    raise AttachmentReadError("Invalid file data URL.")

                data = encoded_data

            max_encoded_length = 4 * ((self.MAX_ATTACHMENT_BYTES + 2) // 3)

            if len(data) > max_encoded_length:
                raise AttachmentReadError(
                    "Attachment exceeds the 10 MiB file-size limit."
                )

            try:
                file_bytes = base64.b64decode(data, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise AttachmentReadError("Invalid encoded file data.") from exc

            return self.process_bytes(safe_name, file_bytes)

        # Never trust preprocessed attachment dictionaries from clients.
        if attachment_type in {
             "text_file", "pdf", "docx", "xlsx", "pptx", "image", "document", "file",
        }:
            if attachment.get("data"):
                attachment = {
                **attachment,
                "type": "file_upload",

        }
        else:
            raise AttachmentReadError(
                "Preprocessed attachments are not accepted from clients."
            )

        return {
            "type": "file",
            "name": None,
            "content": None,
            "status": "unsupported",
        }

    # ==================================================================
    # TEXT / CODE
    # ==================================================================

    def _process_text_file(
        self,
        name: str,
        extension: str,
        data: bytes,
    ) -> dict[str, Any]:
        text = self._decode_text(data)
        content, meta = self._clip(text)

        return {
            "type": "text_file",
            "name": name,
            "extension": extension,
            "content": content,
            "status": "processed",
            **meta,
        }

    @staticmethod
    def _decode_text(data: bytes) -> str:
        """Decode text bytes robustly (BOMs, UTF-8, Windows-1252)."""

        # UTF-32 BOMs must be checked before UTF-16 (the BOMs overlap).
        if data.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
            return data.decode("utf-32", errors="replace")

        if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
            return data.decode("utf-16", errors="replace")

        if data.startswith(codecs.BOM_UTF8):
            return data.decode("utf-8-sig", errors="replace")

        # Binary files (images, archives, ...) contain NUL bytes.
        if b"\x00" in data[:8192]:
            raise AttachmentReadError(
                "This file looks like a binary file, not text. "
                "Please upload a text, PDF or document file."
            )

        for encoding in ("utf-8", "cp1252"):
            try:
                return data.decode(encoding)
            except UnicodeDecodeError:
                continue

        # latin-1 never fails.
        return data.decode("latin-1")

    # ==================================================================
    # PDF
    # ==================================================================

    def _process_pdf(self, name: str, data: bytes) -> dict[str, Any]:
        # The PDF spec allows junk before the header (first 1024 bytes).
        if b"%PDF-" not in data[:1024]:
            raise AttachmentReadError("The uploaded file is not a valid PDF.")

        try:
            from pypdf import PdfReader
        except ImportError as exc:
            logger.error("pypdf is not installed.")
            raise AttachmentReadError(
                "PDF support isn't available right now. Please try again later."
            ) from exc

        try:
            reader = PdfReader(io.BytesIO(data), strict=False)

            if reader.is_encrypted:
                try:
                    decrypted = reader.decrypt("")
                except Exception:
                    decrypted = 0

                if not decrypted:
                    raise AttachmentReadError(
                        "This PDF is password-protected. Please remove the "
                        "password and upload it again."
                    )

            total_pages = len(reader.pages)
            pages_to_read = min(total_pages, self.MAX_PDF_PAGES)
            stopped_early = total_pages > pages_to_read

            parts: list[str] = []
            used = 0

            for index in range(pages_to_read):
                try:
                    text = reader.pages[index].extract_text() or ""
                except Exception:
                    text = ""

                text = text.strip()

                if text:
                    parts.append(f"[Page {index + 1}]\n{text}")
                    used += len(text)

                if used >= self.MAX_EXTRACTED_CHARS:
                    if index + 1 < total_pages:
                        stopped_early = True
                    break

        except AttachmentReadError:
            raise
        except Exception as exc:
            logger.warning("PDF processing failed: %s", exc)
            raise AttachmentReadError(
                "This PDF couldn't be read. It may be damaged or in an "
                "unsupported format."
            ) from exc

        extra: dict[str, Any] = {"page_count": total_pages}

        if not parts:
            return {
                "type": "pdf",
                "name": name,
                "extension": ".pdf",
                "content": (
                    "[No extractable text was found in this PDF. It may be a "
                    "scanned or image-based document.]"
                ),
                "status": "processed",
                "warning": "no_text",
                "truncated": False,
                "char_count": 0,
                **extra,
            }

        content, meta = self._clip(
            "\n\n".join(parts),
            stopped_early=stopped_early,
        )

        return {
            "type": "pdf",
            "name": name,
            "extension": ".pdf",
            "content": content,
            "status": "processed",
            **extra,
            **meta,
        }

    # ==================================================================
    # DOCX
    # ==================================================================

    def _process_docx(self, name: str, data: bytes) -> dict[str, Any]:
        names = self._check_zip(data, "DOCX")

        if (
            "[Content_Types].xml" not in names
            or "word/document.xml" not in names
        ):
            raise AttachmentReadError(
                "The uploaded file is not a valid DOCX document."
            )

        try:
            from docx import Document
            from docx.table import Table
            from docx.text.paragraph import Paragraph
        except ImportError as exc:
            logger.error("python-docx is not installed.")
            raise AttachmentReadError(
                "DOCX support isn't available right now. Please try again later."
            ) from exc

        try:
            document = Document(io.BytesIO(data))
            lines: list[str] = []

            # Walk the body in document order so tables stay in place.
            for child in document.element.body.iterchildren():
                tag = child.tag.rsplit("}", 1)[-1]

                if tag == "p":
                    text = Paragraph(child, document).text.strip()

                    if text:
                        lines.append(text)

                elif tag == "tbl":
                    table = Table(child, document)

                    for row in table.rows:
                        seen: set[int] = set()
                        cells: list[str] = []

                        for cell in row.cells:
                            # Merged cells repeat the same underlying cell.
                            if id(cell._tc) in seen:
                                continue

                            seen.add(id(cell._tc))
                            cells.append(
                                cell.text.strip().replace("\n", " ")
                            )

                        if any(cells):
                            lines.append(" | ".join(cells))

        except Exception as exc:
            logger.warning("DOCX processing failed: %s", exc)
            raise AttachmentReadError(
                "This DOCX file couldn't be read. It may be damaged."
            ) from exc

        content, meta = self._clip("\n".join(lines))

        return {
            "type": "docx",
            "name": name,
            "extension": ".docx",
            "content": content,
            "status": "processed",
            **meta,
        }

    # ==================================================================
    # XLSX
    # ==================================================================

    def _process_xlsx(
        self,
        name: str,
        extension: str,
        data: bytes,
    ) -> dict[str, Any]:
        names = self._check_zip(data, "spreadsheet")

        if "xl/workbook.xml" not in names:
            raise AttachmentReadError(
                "The uploaded file is not a valid XLSX spreadsheet."
            )

        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            logger.error("openpyxl is not installed.")
            raise AttachmentReadError(
                "Spreadsheet support isn't available right now. "
                "Please try again later."
            ) from exc

        parts: list[str] = []
        used = 0
        stopped_early = False
        sheet_count = 0

        try:
            workbook = load_workbook(
                io.BytesIO(data),
                read_only=True,
                data_only=True,
            )
        except Exception as exc:
            logger.warning("XLSX open failed: %s", exc)
            raise AttachmentReadError(
                "This spreadsheet couldn't be read. It may be damaged or "
                "password-protected."
            ) from exc

        try:
            sheets = list(workbook.worksheets)
            sheet_count = len(sheets)

            if sheet_count > self.MAX_XLSX_SHEETS:
                stopped_early = True

            for sheet in sheets[: self.MAX_XLSX_SHEETS]:
                parts.append(f"## Sheet: {sheet.title}")
                rows_read = 0

                for row in sheet.iter_rows(values_only=True):
                    if rows_read >= self.MAX_XLSX_ROWS_PER_SHEET:
                        stopped_early = True
                        break

                    rows_read += 1

                    cells = [
                        ("" if value is None else str(value))
                        .replace("\n", " ")
                        .strip()
                        for value in row[: self.MAX_XLSX_COLUMNS]
                    ]

                    while cells and not cells[-1]:
                        cells.pop()

                    if not cells:
                        continue

                    line = " | ".join(cells)
                    parts.append(line)
                    used += len(line) + 1

                    if used >= self.MAX_EXTRACTED_CHARS:
                        stopped_early = True
                        break

                if used >= self.MAX_EXTRACTED_CHARS:
                    break

        except Exception as exc:
            logger.warning("XLSX processing failed: %s", exc)
            raise AttachmentReadError(
                "This spreadsheet couldn't be read. It may be damaged."
            ) from exc
        finally:
            workbook.close()

        if used == 0:
            return {
                "type": "xlsx",
                "name": name,
                "extension": extension,
                "content": "[This spreadsheet contains no data.]",
                "status": "processed",
                "sheet_count": sheet_count,
                "truncated": False,
                "char_count": 0,
            }

        content, meta = self._clip(
            "\n".join(parts),
            stopped_early=stopped_early,
        )

        return {
            "type": "xlsx",
            "name": name,
            "extension": extension,
            "content": content,
            "status": "processed",
            "sheet_count": sheet_count,
            **meta,
        }

    # ==================================================================
    # PPTX
    # ==================================================================

    def _process_pptx(self, name: str, data: bytes) -> dict[str, Any]:
        names = self._check_zip(data, "presentation")

        if "ppt/presentation.xml" not in names:
            raise AttachmentReadError(
                "The uploaded file is not a valid PPTX presentation."
            )

        try:
            from pptx import Presentation
        except ImportError as exc:
            logger.error("python-pptx is not installed.")
            raise AttachmentReadError(
                "Presentation support isn't available right now. "
                "Please try again later."
            ) from exc

        lines: list[str] = []
        stopped_early = False

        try:
            presentation = Presentation(io.BytesIO(data))
            slides = list(presentation.slides)
            slide_count = len(slides)

            for number, slide in enumerate(slides, start=1):
                if number > self.MAX_PPTX_SLIDES:
                    stopped_early = True
                    break

                lines.append(f"## Slide {number}")

                for shape in slide.shapes:
                    if shape.has_text_frame:
                        text = shape.text_frame.text.strip()

                        if text:
                            lines.append(text)

                    if shape.has_table:
                        for row in shape.table.rows:
                            cells = [
                                cell.text.strip().replace("\n", " ")
                                for cell in row.cells
                            ]

                            if any(cells):
                                lines.append(" | ".join(cells))

                if slide.has_notes_slide:
                    notes_frame = slide.notes_slide.notes_text_frame

                    if notes_frame is not None:
                        notes = notes_frame.text.strip()

                        if notes:
                            lines.append(f"Speaker notes: {notes}")

        except Exception as exc:
            logger.warning("PPTX processing failed: %s", exc)
            raise AttachmentReadError(
                "This presentation couldn't be read. It may be damaged."
            ) from exc

        content, meta = self._clip(
            "\n".join(lines),
            stopped_early=stopped_early,
        )

        return {
            "type": "pptx",
            "name": name,
            "extension": ".pptx",
            "content": content,
            "status": "processed",
            "slide_count": slide_count,
            **meta,
        }

    # ==================================================================
    # IMAGES
    # ==================================================================

    def _process_image(
        self,
        name: str,
        extension: str,
        data: bytes,
    ) -> dict[str, Any]:
        try:
            with Image.open(io.BytesIO(data)) as image:
                actual_format = image.format
                width, height = image.size

                if actual_format not in self.ALLOWED_IMAGE_FORMATS:
                    raise AttachmentReadError(
                        "Unsupported image format. Please use PNG, JPG, "
                        "WEBP or GIF."
                    )

                if width * height > self.MAX_IMAGE_PIXELS:
                    raise AttachmentReadError(
                        "This image is too large. Please upload a smaller one."
                    )

                image.verify()

            # Trust the real image content, not the file extension.
            return {
                "type": "image",
                "name": name,
                "extension": extension,
                "content": None,
                "mime_type": Image.MIME.get(actual_format),
                "width": width,
                "height": height,
                "format": actual_format,
                "status": "processed",
                "image_base64": base64.b64encode(data).decode("ascii"),
                "thumbnail": self._make_thumbnail(data),
            }

        except AttachmentReadError:
            raise
        except (
            UnidentifiedImageError,
            Image.DecompressionBombError,
            OSError,
            SyntaxError,
            ValueError,
        ) as exc:
            raise AttachmentReadError(
                "The uploaded image is invalid or corrupted."
            ) from exc

    def _make_thumbnail(self, data: bytes) -> str | None:
        """Small JPEG preview, stored with the message so the chat can
        show the image again after a refresh."""
        try:
            with Image.open(io.BytesIO(data)) as img:
                thumb = img.convert("RGB")
                thumb.thumbnail((480, 480))
                buf = io.BytesIO()
                thumb.save(buf, format="JPEG", quality=70)
            return "data:image/jpeg;base64," + base64.b64encode(
                buf.getvalue()
            ).decode("ascii")
        except Exception:
            return None

    # ==================================================================
    # HELPERS
    # ==================================================================

    def _unsupported(self, name: str, extension: str) -> dict[str, Any]:
        reason = self.UNSUPPORTED_HINTS.get(
            extension,
            f"Files of type '{extension or 'unknown'}' aren't supported yet.",
        )

        return {
            "type": "file",
            "name": name,
            "extension": extension,
            "content": None,
            "status": "unsupported",
            "reason": reason,
        }

    def _clip(
        self,
        text: str,
        *,
        stopped_early: bool = False,
    ) -> tuple[str, dict[str, Any]]:
        """Remove NUL bytes and cap the text sent to the model."""
        text = text.replace("\x00", "")
        total = len(text)

        truncated = stopped_early or total > self.MAX_EXTRACTED_CHARS

        if total > self.MAX_EXTRACTED_CHARS:
            text = text[: self.MAX_EXTRACTED_CHARS]

        if truncated:
            text += (
                "\n\n[Content truncated: this file is longer than what can "
                "be processed at once.]"
            )

        return text, {"truncated": truncated, "char_count": total}

    def _check_zip(self, data: bytes, label: str) -> set[str]:
        """Validate a zip-based Office file and guard against zip bombs."""
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                infos = archive.infolist()

                if len(infos) > self.MAX_ZIP_ENTRIES:
                    raise AttachmentReadError(
                        f"This {label} file is too complex to process."
                    )

                if (
                    sum(info.file_size for info in infos)
                    > self.MAX_ZIP_UNCOMPRESSED_BYTES
                ):
                    raise AttachmentReadError(
                        f"This {label} file is too large to process."
                    )

                return {info.filename for info in infos}

        except zipfile.BadZipFile as exc:
            raise AttachmentReadError(
                f"This {label} file is damaged or not a valid {label} document."
            ) from exc

    def _safe_filename(self, name: Any) -> str:
        if not isinstance(name, str) or not name.strip():
            raise AttachmentReadError("Uploaded attachment must have a filename.")

        # Drop control characters, then keep only the final path component.
        cleaned = "".join(ch for ch in name if ch.isprintable())
        safe = Path(cleaned.replace("\\", "/")).name.strip()

        if safe in {"", ".", ".."}:
            raise AttachmentReadError("Invalid attachment filename.")

        if len(safe) > 200:
            suffix = Path(safe).suffix[:20]
            safe = safe[: 200 - len(suffix)] + suffix

        return safe