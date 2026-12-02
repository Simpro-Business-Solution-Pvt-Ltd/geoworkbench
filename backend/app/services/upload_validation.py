"""Checks that an uploaded file matches the source type chosen for it.

Before December 2026 any file was accepted for any type (a .txt as "LAS" or "Excel") and only failed
later at Process. Uploads are now refused up front with a message that says what was expected.
The check looks at both the file extension and the first bytes of the content.
"""

from pathlib import Path
from typing import BinaryIO

_EXCEL_EXTENSIONS = {".xlsx", ".xlsm", ".xls", ".csv"}
_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif", ".bmp", ".tif", ".tiff"}

_RULES: dict[str, tuple[set[str], str]] = {
    "excel": (_EXCEL_EXTENSIONS, "an Excel workbook (.xlsx, .xls) or CSV file"),
    "las": ({".las"}, "a LAS log (.las)"),
    "geophysical_pdf": ({".pdf"}, "a PDF file"),
    "pinnacle_pdf": ({".pdf"}, "a PDF file"),
    "corebox_image": (_IMAGE_EXTENSIONS, "an image (JPEG, PNG, HEIC, ...)"),
    "site_photo": (_IMAGE_EXTENSIONS, "an image (JPEG, PNG, HEIC, ...)"),
    "images": (_IMAGE_EXTENSIONS, "an image (JPEG, PNG, HEIC, ...)"),
}


def _looks_like_image(head: bytes) -> bool:
    return (
        head.startswith(b"\xff\xd8\xff")  # JPEG
        or head.startswith(b"\x89PNG\r\n\x1a\n")
        or head[:6] in (b"GIF87a", b"GIF89a")
        or (head.startswith(b"RIFF") and head[8:12] == b"WEBP")
        or head[4:12] in (b"ftypheic", b"ftypheix", b"ftypmif1", b"ftyphevc", b"ftypmsf1")
        or head.startswith(b"BM")
        or head[:4] in (b"II*\x00", b"MM\x00*")
    )


def _content_matches(file_type: str, extension: str, head: bytes) -> bool:
    if file_type == "excel":
        if extension in {".xlsx", ".xlsm"}:
            return head.startswith(b"PK\x03\x04")  # zip container
        if extension == ".xls":
            return head.startswith(b"\xd0\xcf\x11\xe0")  # OLE2
        return b"\x00" not in head[:4096]  # CSV is text
    if file_type == "las":
        text = head.decode("latin-1", errors="ignore").upper()
        return "~V" in text and ("~W" in text or "~C" in text)
    if file_type in {"geophysical_pdf", "pinnacle_pdf"}:
        return head.lstrip()[:5] == b"%PDF-"
    if file_type in {"corebox_image", "site_photo", "images"}:
        return _looks_like_image(head)
    return True


def validate_upload(file_type: str, filename: str | None, stream: BinaryIO) -> None:
    """Raise ValueError when the file does not match its declared type. Leaves the stream at offset 0."""
    rule = _RULES.get(file_type)
    if rule is None:
        return  # other types (mobile forms, ...) are not content-checked
    extensions, expected = rule
    name = filename or "upload"
    extension = Path(name).suffix.lower()
    if extension not in extensions:
        raise ValueError(f'"{name}" is not {expected}. Choose the right source type or file.')
    position = stream.tell()
    head = stream.read(65536)
    stream.seek(position)
    if not head:
        raise ValueError(f'"{name}" is empty.')
    if not _content_matches(file_type, extension, head):
        raise ValueError(f'"{name}" has a {extension} name but its content is not {expected}.')
