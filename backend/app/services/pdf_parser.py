from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re


@dataclass(slots=True)
class ParsedPdfPage:
    """One parsed PDF page with page index and extracted text."""

    page_number: int
    text: str


class PdfParserService:
    """PDF parsing adapter.

    This service isolates provider dependency (`pypdf`) from graph nodes and
    extractor orchestration. If `pypdf` is unavailable in the environment,
    parsing degrades gracefully with explicit warnings.
    """

    def parse(self, file_path: str) -> tuple[list[ParsedPdfPage], list[str]]:
        path = Path(file_path)
        if not path.exists():
            return [], [f"pdf_not_found:{file_path}"]

        try:
            from pypdf import PdfReader  # type: ignore
        except Exception:
            return [], ["pdf_dependency_missing:pypdf"]

        try:
            reader = PdfReader(str(path))
            pages: list[ParsedPdfPage] = []
            warnings: list[str] = []
            for idx, page in enumerate(reader.pages, start=1):
                text = page.extract_text() or ""
                text, repaired = self._repair_text_if_needed(text)
                if repaired:
                    warnings.append(f"pdf_text_repaired_mojibake:page:{idx}")
                pages.append(ParsedPdfPage(page_number=idx, text=text))
            if not pages:
                return [], [f"pdf_no_pages:{file_path}"]
            return pages, warnings
        except Exception as exc:  # noqa: BLE001
            return [], [f"pdf_parse_failed:{file_path}:{exc}"]

    def _repair_text_if_needed(self, text: str) -> tuple[str, bool]:
        """Repair common UTF-8 mojibake patterns from PDF text extraction.

        Typical bad sample:
        - "ä¿é©..." (UTF-8 bytes interpreted as latin-1/cp1252)
        """

        if not text:
            return text, False

        original_score = self._text_quality_score(text)
        original_marker_count = self._mojibake_marker_count(text)
        original_cjk_count = len(re.findall(r"[\u4e00-\u9fff]", text))

        candidates: list[str] = []
        byte_candidate = self._decode_utf8_from_codepoints(text)
        if byte_candidate:
            candidates.append(byte_candidate)
        for encoding in ("latin1", "cp1252"):
            try:
                candidates.append(text.encode(encoding, errors="replace").decode("utf-8", errors="replace"))
            except Exception:
                continue

        best_text = text
        best_score = original_score
        for candidate in candidates:
            score = self._text_quality_score(candidate)
            if score > best_score:
                best_text = candidate
                best_score = score

        best_cjk_count = len(re.findall(r"[\u4e00-\u9fff]", best_text))

        repaired = (
            best_text != text
            and (
                (original_cjk_count == 0 and best_cjk_count > 0)
                or (original_marker_count > 0 and best_score >= (original_score + 0.05))
            )
        )
        return (best_text if repaired else text), repaired

    def _decode_utf8_from_codepoints(self, text: str) -> str | None:
        data = bytearray()
        for ch in text:
            code = ord(ch)
            if code <= 255:
                data.append(code)
            else:
                return None
        try:
            return bytes(data).decode("utf-8", errors="replace")
        except Exception:
            return None

    def _text_quality_score(self, text: str) -> float:
        length = len(text)
        if length == 0:
            return 0.0

        cjk_count = len(re.findall(r"[\u4e00-\u9fff]", text))
        control_count = len(re.findall(r"[\u0080-\u009f\ufffd]", text))
        marker_count = self._mojibake_marker_count(text)
        printable_count = sum(1 for ch in text if ch.isprintable() or ch in "\n\r\t")

        cjk_ratio = cjk_count / length
        control_ratio = control_count / length
        marker_ratio = marker_count / length
        printable_ratio = printable_count / length

        return (cjk_ratio * 4.0) + printable_ratio - (control_ratio * 2.0) - (marker_ratio * 1.5)

    def _mojibake_marker_count(self, text: str) -> int:
        # Common broken ranges in UTF-8->latin-1/cp1252 mojibake.
        return len(re.findall(r"[\u0080-\u00bf\u00c0-\u00ff\ufffd]", text))


pdf_parser_service = PdfParserService()
