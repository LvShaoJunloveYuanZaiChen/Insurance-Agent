from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.core.settings import get_settings
from app.schemas.document import InputDocument, SourceKind, UploadDocumentsResponse
from app.services.case_store import case_store
from app.services.document_intake import build_document_catalog

router = APIRouter(tags=["upload"])


@router.post("/upload/init")
def init_upload_session() -> dict:
    """Legacy placeholder endpoint kept for backward compatibility."""

    return {"status": "placeholder", "message": "upload init flow will be implemented in stage-3"}


@router.post("/upload-real-files", response_model=UploadDocumentsResponse)
async def upload_real_files(
    case_id: str = Form(...),
    files: list[UploadFile] = File(...),
    user_id: str | None = Form(default=None),
) -> UploadDocumentsResponse:
    """Upload real files and persist local paths for real-mode parsing."""

    case_id = case_id.strip()
    if not case_id:
        raise HTTPException(status_code=422, detail="case_id cannot be empty")

    settings = get_settings()
    case_dir = settings.uploads_root / case_id
    case_dir.mkdir(parents=True, exist_ok=True)

    documents: list[InputDocument] = []
    for file in files:
        safe_name = Path(file.filename or f"upload-{uuid4().hex}.bin").name
        doc_id = str(uuid4())
        target_path = case_dir / f"{doc_id}_{safe_name}"
        content = await file.read()
        target_path.write_bytes(content)

        documents.append(
            InputDocument(
                document_id=doc_id,
                filename=safe_name,
                mime_type=file.content_type or "application/octet-stream",
                content_text=None,
                local_path=str(target_path),
                source_kind=SourceKind.upload,
            )
        )

    catalog = build_document_catalog(documents)
    case_store.upsert(
        case_id,
        {
            "status": "uploaded_real_files",
            "user_id": user_id,
            "documents": [doc.model_dump(mode="json") for doc in documents],
            "document_catalog": [item.model_dump(mode="json") for item in catalog],
            "extraction_mode": "real",
        },
    )

    return UploadDocumentsResponse(
        case_id=case_id,
        documents_count=len(catalog),
        document_catalog=catalog,
    )
