from pathlib import Path
from uuid import uuid4

from app.services.pdf_parser import PdfParserService


def test_pdf_parser_missing_file_returns_warning():
    service = PdfParserService()
    temp_dir = Path(__file__).resolve().parent / ".tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    missing = temp_dir / f"missing-{uuid4()}.pdf"

    pages, warnings = service.parse(str(missing))

    assert pages == []
    assert any(item.startswith("pdf_not_found:") for item in warnings)


def test_pdf_parser_repairs_utf8_mojibake_text():
    service = PdfParserService()
    broken = "ä¿é©åå"

    repaired, changed = service._repair_text_if_needed(broken)

    assert changed is True
    assert "保险合同" in repaired
