from pathlib import Path
import uuid


from app.services.rag import RAGService


class KBIngestionService:
    def __init__(self) -> None:
        self.rag = RAGService()

    def extract_text(self, file_path: str) -> str:
        path = Path(file_path)
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            text_parts: list[str] = []
            try:
                import pdfplumber

                with pdfplumber.open(file_path) as pdf:
                    for page in pdf.pages:
                        text = page.extract_text() or ""
                        text_parts.append(text)
            except Exception:
                import fitz  # PyMuPDF fallback

                doc = fitz.open(file_path)
                for page in doc:
                    text_parts.append(page.get_text("text"))
            return "\n".join(text_parts).strip()

        return path.read_text(encoding="utf-8", errors="ignore")

    def chunk_text(self, text: str, chunk_size: int = 1200, overlap: int = 200) -> list[str]:
        chunks: list[str] = []
        start = 0
        n = len(text)
        while start < n:
            end = min(start + chunk_size, n)
            chunks.append(text[start:end])
            if end == n:
                break
            start = max(end - overlap, start + 1)
        return chunks

    def ingest_document(self, *, doc_id: str, org_id: str, title: str, file_path: str) -> int:
        text = self.extract_text(file_path)
        chunks = self.chunk_text(text)
        chunk_payload = []
        for idx, chunk in enumerate(chunks):
            chunk_id = str(uuid.uuid4())
            chunk_payload.append(
                {
                    "chunk_id": chunk_id,
                    "text": chunk,
                    "metadata": {
                        "org_id": org_id,
                        "doc_id": doc_id,
                        "chunk_id": chunk_id,
                        "title": title,
                        "chunk_index": idx,
                    },
                }
            )
        if chunk_payload:
            self.rag.index_chunks(chunk_payload)
        return len(chunk_payload)
