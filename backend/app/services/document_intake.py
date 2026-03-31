from __future__ import annotations

from app.schemas.document import DocumentCatalogItem, InputDocument


def build_document_catalog(documents: list[InputDocument]) -> list[DocumentCatalogItem]:
    """Convert inbound documents into canonical ingest catalog records.

    This function intentionally stays OCR-agnostic for now. Stage-2 can replace
    `content_text` with OCR outputs while keeping the same return shape.
    """

    catalog: list[DocumentCatalogItem] = []
    for doc in documents:
        catalog.append(
            DocumentCatalogItem(
                document_id=doc.document_id,
                filename=doc.filename,
                mime_type=doc.mime_type,
                text_preview=(doc.content_text or "")[:180],
                source_kind=doc.source_kind,
            )
        )
    return catalog
