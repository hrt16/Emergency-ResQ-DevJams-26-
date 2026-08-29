"""
ChromaDB-backed vector store for the RAG knowledge base: safety SOPs, fire
safety guidelines, industrial safety manuals, first-aid documents, sensor
documentation, and previously logged incidents / successful actions.
"""

from __future__ import annotations

import uuid
from functools import lru_cache

try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    HAS_CHROMADB = True
except ImportError:
    HAS_CHROMADB = False

from config.settings import settings
from rag.embeddings import embed_query, embed_texts
from utils.logger import get_logger

logger = get_logger(__name__)


@lru_cache
def get_chroma_client():
    if not HAS_CHROMADB:
        return None
    try:
        return chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    except Exception as exc:
        logger.warning("ChromaDB persistent client init failed ({}). Using in-memory fallback.", exc)
        return None


class VectorStore:
    """Wrapper around ChromaDB with in-memory fallback."""

    def __init__(self, collection_name: str | None = None):
        self.collection_name = collection_name or settings.chroma_collection_name
        self.client = get_chroma_client()
        self._in_memory_docs: list[dict] = []
        if self.client:
            try:
                self.collection = self.client.get_or_create_collection(
                    name=self.collection_name,
                    metadata={"hnsw:space": "cosine"},
                )
            except Exception:
                self.collection = None
        else:
            self.collection = None


    def add_documents(
        self,
        texts: list[str],
        metadatas: list[dict] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        """Embed and insert documents. Returns the generated/used IDs."""
        if not texts:
            return []

        ids = ids or [str(uuid.uuid4()) for _ in texts]
        metadatas = metadatas or [{} for _ in texts]

        if self.collection is not None:
            try:
                embeddings = embed_texts(texts)
                self.collection.add(
                    ids=ids,
                    embeddings=embeddings,
                    documents=texts,
                    metadatas=metadatas,
                )
                logger.info("Indexed {} document(s) into ChromaDB '{}'", len(texts), self.collection.name)
                return ids
            except Exception as exc:
                logger.warning("ChromaDB add failed ({}), storing in-memory", exc)

        for text, meta, doc_id in zip(texts, metadatas, ids):
            self._in_memory_docs.append({"id": doc_id, "text": text, "metadata": meta})
        logger.info("Indexed {} document(s) in-memory", len(texts))
        return ids

    def upsert_documents(self, documents: list[dict]) -> list[str]:
        """Accepts list of dicts: [{'id': ..., 'text': ..., 'metadata': ...}] and indexes them."""
        if not documents:
            return []
        texts = [d["text"] for d in documents]
        metadatas = [d.get("metadata", {}) for d in documents]
        ids = [d.get("id", str(uuid.uuid4())) for d in documents]
        return self.add_documents(texts=texts, metadatas=metadatas, ids=ids)


    def query(self, query_text: str, top_k: int | None = None, where: dict | None = None) -> list[dict]:
        """Query the collection and return a list of {text, metadata, distance, id} dicts."""
        top_k = top_k or settings.rag_top_k

        if self.collection is not None:
            try:
                query_embedding = embed_query(query_text)
                results = self.collection.query(
                    query_embeddings=[query_embedding],
                    n_results=top_k,
                    where=where,
                )
                output = []
                docs = results.get("documents", [[]])[0]
                metas = results.get("metadatas", [[]])[0]
                ids = results.get("ids", [[]])[0]
                distances = results.get("distances", [[]])[0]

                for doc, meta, doc_id, dist in zip(docs, metas, ids, distances):
                    output.append({"id": doc_id, "text": doc, "metadata": meta, "distance": dist})
                return output
            except Exception as exc:
                logger.warning("ChromaDB query failed ({}), using in-memory store", exc)

        # In-memory keyword match ranking
        query_words = set(query_text.lower().split())
        scored = []
        for d in self._in_memory_docs:
            doc_words = set(d["text"].lower().split())
            overlap = len(query_words.intersection(doc_words))
            scored.append((overlap, d))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored[:top_k]]

    def count(self) -> int:
        if self.collection is not None:
            try:
                return self.collection.count()
            except Exception:
                pass
        return len(self._in_memory_docs)



# Process-wide singleton
vector_store = VectorStore()
