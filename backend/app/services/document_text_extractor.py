from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from app.schemas.document import ClassifiedDocument, InputDocument, ParsedDocumentChunk, RawDocumentPage
from app.services.image_ocr_adapter import image_ocr_adapter_service
from app.services.pdf_parser import pdf_parser_service


class DocumentTextExtractorService:
    """Extract page-level text and build chunk-level inputs for LLM extraction."""

    CHUNK_SIZE = 900

    def extract(
        self,
        *,
        documents: list[InputDocument],
        classified_documents: list[ClassifiedDocument],
    ) -> tuple[list[RawDocumentPage], list[ParsedDocumentChunk], list[str]]:
        """Extract page texts from real documents.

        Extraction priority:
        1) Use `content_text` if already provided.
        2) Use `local_path` PDF parser for PDF files.
        3) Use image OCR adapter for image files.
        4) Record warnings when text is unavailable.
        """

        doc_by_id = {doc.document_id: doc for doc in documents}
        pages: list[RawDocumentPage] = []
        warnings: list[str] = []

        for classified in classified_documents:
            doc = doc_by_id.get(classified.document_id)
            if doc is None:
                warnings.append(f"doc_missing:{classified.document_id}")
                continue

            if doc.content_text:
                text = doc.content_text.strip()
                pages.append(
                    RawDocumentPage(
                        document_id=doc.document_id,
                        filename=doc.filename,
                        page_number=1,
                        text=text,
                        snippet=text[:180],
                        parser_name="inline_content",
                        source_kind=doc.source_kind,
                    )
                )
                continue

            if self._is_pdf(doc):
                parsed_pages, parse_warnings = pdf_parser_service.parse(doc.local_path or "")
                warnings.extend(parse_warnings)
                for parsed in parsed_pages:
                    text = parsed.text.strip()
                    pages.append(
                        RawDocumentPage(
                            document_id=doc.document_id,
                            filename=doc.filename,
                            page_number=parsed.page_number,
                            text=text,
                            snippet=text[:180],
                            parser_name="pdf_parser",
                            source_kind=doc.source_kind,
                        )
                    )
                continue

            if self._is_image(doc):
                ocr_pages, ocr_warnings = image_ocr_adapter_service.extract_text_from_image(doc.local_path or "")
                warnings.extend(ocr_warnings)
                for parsed in ocr_pages:
                    text = parsed.text.strip()
                    pages.append(
                        RawDocumentPage(
                            document_id=doc.document_id,
                            filename=doc.filename,
                            page_number=parsed.page_number,
                            text=text,
                            snippet=text[:180],
                            parser_name="image_ocr_adapter",
                            source_kind=doc.source_kind,
                        )
                    )
                continue

            warnings.append(f"unsupported_document_source:{doc.filename}")

        chunks = self._build_chunks(pages)
        return pages, chunks, warnings

    def _build_chunks(self, pages: list[RawDocumentPage]) -> list[ParsedDocumentChunk]:
        chunks: list[ParsedDocumentChunk] = []
        for page in pages:
            text = page.text.strip()
            if not text:
                continue
            for idx in range(0, len(text), self.CHUNK_SIZE):
                piece = text[idx : idx + self.CHUNK_SIZE]
                chunks.append(
                    ParsedDocumentChunk(
                        chunk_id=f"chunk-{uuid4()}",
                        document_id=page.document_id,
                        filename=page.filename,
                        page_number=page.page_number,
                        text=piece,
                    )
                )
        return chunks

    def _is_pdf(self, doc: InputDocument) -> bool:
        return doc.mime_type.lower() == "application/pdf" or Path(doc.filename).suffix.lower() == ".pdf"

    def _is_image(self, doc: InputDocument) -> bool:
        mime = doc.mime_type.lower()
        suffix = Path(doc.filename).suffix.lower()
        return mime.startswith("image/") or suffix in {".png", ".jpg", ".jpeg", ".bmp", ".webp"}


document_text_extractor_service = DocumentTextExtractorService()
