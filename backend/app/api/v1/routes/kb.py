from pathlib import Path
import uuid
import mimetypes

from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app import crud
from app.schemas import KBUploadOut, KBDocumentOut, KBContentOut, KBContentUpdate
from app.core.config import settings
from app.core.tenant import resolve_org_id
from app.services.rag import RAGService
from app.services.kb_ingestion import KBIngestionService

router = APIRouter(prefix="/kb")

TEXT_EDITABLE_SUFFIXES = {".txt", ".md", ".csv", ".json", ".log"}


def _backend_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _kb_storage_root() -> Path:
    configured = Path(settings.kb_storage_path)
    if configured.is_absolute():
        return configured.resolve()
    return (_backend_root() / configured).resolve()


def _is_within_allowed_roots(file_path: Path) -> bool:
    allowed_roots = {
        _kb_storage_root(),
        Path(settings.kb_storage_path).resolve(),
    }
    for root in allowed_roots:
        try:
            file_path.relative_to(root)
            return True
        except ValueError:
            continue
    return False


def _resolve_document_path(storage_path: str) -> Path:
    raw = Path(storage_path)

    candidates: list[Path] = []
    if raw.is_absolute():
        candidates.append(raw.resolve())
    else:
        candidates.append((Path.cwd() / raw).resolve())
        candidates.append((_backend_root() / raw).resolve())
        candidates.append((_kb_storage_root() / raw.name).resolve())

    existing = [c for c in candidates if c.exists() and _is_within_allowed_roots(c)]
    if existing:
        return existing[0]

    # Fallback to first safe candidate so write operations can still validate intent
    for candidate in candidates:
        if _is_within_allowed_roots(candidate):
            return candidate

    raise HTTPException(status_code=400, detail="Invalid document path")


@router.post("/documents", response_model=KBUploadOut)
async def upload_document(
    title: str = Form(...),
    tags: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> KBUploadOut:
    storage_root = _kb_storage_root()
    storage_root.mkdir(parents=True, exist_ok=True)

    file_id = str(uuid.uuid4())
    safe_filename = Path(file.filename or "document").name
    target_path = storage_root / f"{file_id}_{safe_filename}"
    content = await file.read()
    target_path.write_bytes(content)

    doc = crud.create_kb_document(
        db,
        title=title,
        filename=safe_filename,
        storage_path=str(target_path),
        tags=[t.strip() for t in tags.split(",") if t.strip()],
    )
    
    # Process KB document synchronously (no Redis/RQ dependency)
    try:
        crud.update_kb_status(db, doc, "INDEXING")
        ingestor = KBIngestionService()
        ingestor.ingest_document(doc_id=doc.id, org_id=doc.org_id, title=doc.title, file_path=doc.storage_path)
        crud.update_kb_status(db, doc, "INDEXED")
        crud.add_audit_event(db, action="kb_document_indexed", entity_type="kb_document", entity_id=doc.id)
    except Exception as exc:
        crud.update_kb_status(db, doc, "FAILED", str(exc))
    
    return KBUploadOut(doc_id=doc.id, ingestion_status=doc.ingestion_status)


@router.get("/documents", response_model=list[KBDocumentOut])
def list_documents(db: Session = Depends(get_db)) -> list[KBDocumentOut]:
    return crud.list_kb_documents(db)


@router.get("/documents/{doc_id}", response_model=KBDocumentOut)
def get_document(doc_id: str, db: Session = Depends(get_db)) -> KBDocumentOut:
    doc = crud.get_kb_document(db, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: str, db: Session = Depends(get_db)) -> dict:
    doc = crud.get_kb_document(db, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = _resolve_document_path(doc.storage_path)
    file_deleted = False
    if file_path.exists():
        file_path.unlink()
        file_deleted = True

    rag = RAGService()
    rag.delete_document_chunks(doc_id=doc.id, org_id=doc.org_id)

    db.delete(doc)
    db.commit()
    crud.add_audit_event(db, action="kb_document_deleted", entity_type="kb_document", entity_id=doc.id)

    return {"deleted": True, "doc_id": doc_id, "file_deleted": file_deleted}


@router.get("/documents/{doc_id}/content", response_model=KBContentOut)
def get_document_content(doc_id: str, db: Session = Depends(get_db)) -> KBContentOut:
    doc = crud.get_kb_document(db, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = _resolve_document_path(doc.storage_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk. Re-upload this KB document.")

    editable = file_path.suffix.lower() in TEXT_EDITABLE_SUFFIXES
    content = None
    if editable:
        content = file_path.read_text(encoding="utf-8", errors="ignore")

    return KBContentOut(doc_id=doc.id, filename=doc.filename, editable=editable, content=content)


@router.get("/documents/{doc_id}/file")
def open_document_file(doc_id: str, db: Session = Depends(get_db)) -> FileResponse:
    doc = crud.get_kb_document(db, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = _resolve_document_path(doc.storage_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk. Re-upload this KB document.")

    media_type, _ = mimetypes.guess_type(doc.filename)
    return FileResponse(path=file_path, filename=doc.filename, media_type=media_type or "application/octet-stream")


@router.put("/documents/{doc_id}/content", response_model=KBUploadOut)
def update_document_content(doc_id: str, payload: KBContentUpdate, db: Session = Depends(get_db)) -> KBUploadOut:
    doc = crud.get_kb_document(db, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = _resolve_document_path(doc.storage_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk. Re-upload this KB document.")

    if file_path.suffix.lower() not in TEXT_EDITABLE_SUFFIXES:
        raise HTTPException(status_code=400, detail="Editing is supported only for text-based files")

    file_path.write_text(payload.content, encoding="utf-8")

    try:
        crud.update_kb_status(db, doc, "INDEXING")
        ingestor = KBIngestionService()
        ingestor.ingest_document(doc_id=doc.id, org_id=doc.org_id, title=doc.title, file_path=doc.storage_path)
        crud.update_kb_status(db, doc, "INDEXED")
        crud.add_audit_event(db, action="kb_document_updated", entity_type="kb_document", entity_id=doc.id)
    except Exception as exc:
        crud.update_kb_status(db, doc, "FAILED", str(exc))

    return KBUploadOut(doc_id=doc.id, ingestion_status=doc.ingestion_status)


@router.post("/documents/{doc_id}/reindex", response_model=KBUploadOut)
def reindex_document(doc_id: str, db: Session = Depends(get_db)) -> KBUploadOut:
    doc = crud.get_kb_document(db, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Process KB document synchronously (no Redis/RQ dependency)
    try:
        crud.update_kb_status(db, doc, "INDEXING")
        ingestor = KBIngestionService()
        ingestor.ingest_document(doc_id=doc.id, org_id=doc.org_id, title=doc.title, file_path=doc.storage_path)
        crud.update_kb_status(db, doc, "INDEXED")
        crud.add_audit_event(db, action="kb_document_reindexed", entity_type="kb_document", entity_id=doc.id)
    except Exception as exc:
        crud.update_kb_status(db, doc, "FAILED", str(exc))
    
    return KBUploadOut(doc_id=doc.id, ingestion_status=doc.ingestion_status)


@router.get("/quality")
def kb_quality_check(q: str, top_k: int = 8, org_id: str | None = None) -> dict:
    rag = RAGService()
    return rag.retrieve_with_diagnostics(query=q, org_id=resolve_org_id(org_id), top_k=top_k)
