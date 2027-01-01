from pathlib import Path

from app.core.config import settings
from app.services.azure_openai import AzureOpenAIService


class RAGService:
    def __init__(self) -> None:
        self.client = self._build_client()
        self.collection = self._build_collection()
        self.embedding_service = AzureOpenAIService()

    def _build_client(self):
        try:
            from chromadb import HttpClient

            http_client = HttpClient(host=settings.chroma_host, port=settings.chroma_port)
            http_client.heartbeat()
            return http_client
        except Exception:
            try:
                from chromadb import PersistentClient

                base_path = Path(settings.kb_storage_path)
                chroma_path = base_path / "chroma_local"
                chroma_path.mkdir(parents=True, exist_ok=True)
                return PersistentClient(path=str(chroma_path))
            except Exception:
                return None

    def _build_collection(self):
        if self.client is None:
            return _FallbackCollection()
        try:
            return self.client.get_or_create_collection("kb_chunks")
        except Exception:
            return _FallbackCollection()

    def index_chunks(self, chunks: list[dict]) -> None:
        texts = [chunk["text"] for chunk in chunks]
        ids = [chunk["chunk_id"] for chunk in chunks]
        metadatas = [chunk["metadata"] for chunk in chunks]
        
        # Try to use Azure embeddings, fall back to Chroma default if unavailable
        embeddings = None
        try:
            embeddings = self.embedding_service.embed_texts(texts)
        except Exception:
            # If Azure embeddings fail, Chroma will use its default embedding function
            pass
        
        if embeddings:
            self.collection.add(ids=ids, documents=texts, metadatas=metadatas, embeddings=embeddings)
        else:
            # Let Chroma generate embeddings with its default function
            self.collection.add(ids=ids, documents=texts, metadatas=metadatas)

    def retrieve(self, query: str, org_id: str, top_k: int = 8) -> list[dict]:
        try:
            # Try to use Azure embeddings first
            embedding = self.embedding_service.embed_texts([query])[0]
            result = self.collection.query(
                query_embeddings=[embedding],
                n_results=top_k,
                where={"org_id": org_id},
            )
        except Exception:
            # Fall back to text-based query using Chroma's built-in embedding
            result = self.collection.query(
                query_texts=[query],
                n_results=top_k,
                where={"org_id": org_id},
            )

        docs = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        records: list[dict] = []
        for i, text in enumerate(docs):
            metadata = metadatas[i] if i < len(metadatas) else {}
            score = 1 - distances[i] if i < len(distances) and distances[i] is not None else None
            records.append(
                {
                    "doc_id": metadata.get("doc_id"),
                    "chunk_id": metadata.get("chunk_id"),
                    "title": metadata.get("title"),
                    "snippet": text[:700],
                    "score": score,
                }
            )
        return records

    def retrieve_with_diagnostics(self, query: str, org_id: str, top_k: int = 8) -> dict:
        embedding_error: str | None = None
        embedding = None
        used_text_query = False
        
        try:
            embedding = self.embedding_service.embed_texts([query])[0]
        except Exception as exc:
            embedding_error = str(exc)
            # Try text-based query as fallback
            used_text_query = True

        result = None
        if embedding is not None:
            result = self.collection.query(
                query_embeddings=[embedding],
                n_results=top_k,
                where={"org_id": org_id},
            )
        else:
            # Use text-based query when embeddings unavailable
            result = self.collection.query(
                query_texts=[query],
                n_results=top_k,
                where={"org_id": org_id},
            )

        docs = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        records: list[dict] = []
        scores: list[float] = []
        for i, text in enumerate(docs):
            metadata = metadatas[i] if i < len(metadatas) else {}
            score = 1 - distances[i] if i < len(distances) and distances[i] is not None else None
            if score is not None:
                scores.append(score)
            records.append(
                {
                    "doc_id": metadata.get("doc_id"),
                    "chunk_id": metadata.get("chunk_id"),
                    "title": metadata.get("title"),
                    "snippet": text[:700],
                    "score": score,
                }
            )

        diagnostics = {
            "query": query,
            "top_k": top_k,
            "source_count": len(records),
            "avg_score": round(sum(scores) / len(scores), 4) if scores else None,
            "max_score": round(max(scores), 4) if scores else None,
            "embedding_error": embedding_error,
            "used_text_query_fallback": used_text_query,
            "llm_config": self.embedding_service.get_configuration_status(),
        }
        return {"diagnostics": diagnostics, "results": records}

    def delete_document_chunks(self, doc_id: str, org_id: str) -> None:
        try:
            self.collection.delete(where={"doc_id": doc_id, "org_id": org_id})
        except Exception:
            return


class _FallbackCollection:
    def add(self, ids=None, documents=None, metadatas=None, embeddings=None):
        return None

    def query(self, query_embeddings=None, query_texts=None, n_results=None, where=None):
        return {"documents": [[]], "metadatas": [[]], "distances": [[]]}

    def delete(self, where=None):
        return None
