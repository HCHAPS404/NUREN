"""Clinical document indexer (RAG).

Indexes CSV, PDF, and TXT clinical content into the `document_embeddings`
table (pgvector). Selection of an embedding provider is controlled by
`settings.EMBEDDING_PROVIDER`:

  • vertex                 → text-multilingual-embedding-002 via Vertex AI
  • sentence-transformers  → local multilingual model
  • mock                   → deterministic hash-based 768-dim vectors
                              (no network, for CI / skeleton bring-up)

The query API (`query_rag`) is what `app/agents/tools/rag_query.py` uses.
"""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Any

import psycopg
from pgvector.psycopg import register_vector

from app.core.config import settings

logger = logging.getLogger(__name__)


# ── Embedding providers ────────────────────────────────────────────


class _Embedder:
    dim: int

    def embed_documents(self, texts: list[str]) -> list[list[float]]:  # pragma: no cover
        raise NotImplementedError

    def embed_query(self, text: str) -> list[float]:  # pragma: no cover
        raise NotImplementedError


class _MockEmbedder(_Embedder):
    """Hash-based deterministic 768-dim embeddings (no network)."""

    def __init__(self, dim: int = 768) -> None:
        self.dim = dim

    def _hash_vec(self, text: str) -> list[float]:
        h = hashlib.sha256(text.encode("utf-8")).digest()
        floats: list[float] = []
        i = 0
        while len(floats) < self.dim:
            chunk = h[i % len(h)]
            floats.append((chunk - 128) / 128.0)
            i += 1
        return floats

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._hash_vec(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._hash_vec(text)


class _VertexEmbedder(_Embedder):  # pragma: no cover — requires Vertex
    def __init__(self) -> None:
        from langchain_google_vertexai import VertexAIEmbeddings

        self._client = VertexAIEmbeddings(model_name=settings.EMBEDDING_MODEL)
        self.dim = settings.EMBEDDING_DIMENSION

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._client.embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._client.embed_query(text)


class _SentenceTransformersEmbedder(_Embedder):  # pragma: no cover
    def __init__(self) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(
            "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
        )
        self.dim = 768

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [list(map(float, v)) for v in self._model.encode(texts, normalize_embeddings=True)]

    def embed_query(self, text: str) -> list[float]:
        return list(map(float, self._model.encode([text], normalize_embeddings=True)[0]))


def _build_embedder() -> _Embedder:
    provider = settings.EMBEDDING_PROVIDER
    if provider == "vertex":
        try:
            return _VertexEmbedder()
        except Exception as exc:
            logger.warning("vertex_embedder_unavailable, using mock: %s", exc)
            return _MockEmbedder()
    if provider == "sentence-transformers":
        try:
            return _SentenceTransformersEmbedder()
        except Exception as exc:
            logger.warning("sentence_transformers_unavailable, using mock: %s", exc)
            return _MockEmbedder()
    return _MockEmbedder()


# ── Indexer ────────────────────────────────────────────────────────


class ClinicalDocumentIndexer:
    """Indexes documents into pgvector and runs similarity queries."""

    CHUNK_SIZE = 512
    CHUNK_OVERLAP = 64

    def __init__(self, dsn: str | None = None) -> None:
        self.dsn = dsn or settings.DATABASE_SYNC_URL
        self.embedder = _build_embedder()

    # ── Internal: connection helper ────────────────────────────────
    def _connect(self) -> psycopg.Connection:
        conn = psycopg.connect(self.dsn)
        try:
            register_vector(conn)
        except Exception as exc:
            logger.warning("pgvector_register_failed: %s", exc)
        return conn

    # ── Indexing API ───────────────────────────────────────────────
    def index_text_chunks(
        self,
        texts: list[str],
        country_code: str,
        source_file: str,
        doc_type: str,
        valid_until: str | None = None,
        language: str = "es",
    ) -> int:
        if not texts:
            return 0
        vectors = self.embedder.embed_documents(texts)
        inserted = 0
        with self._connect() as conn, conn.cursor() as cur:
            for text, vec in zip(texts, vectors, strict=True):
                cur.execute(
                    """
                    INSERT INTO document_embeddings
                        (country_code, doc_type, source_file, content, embedding, valid_until, language)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (country_code, doc_type, source_file, text, vec, valid_until, language),
                )
                inserted += 1
            conn.commit()
        logger.info("indexed_chunks count=%s country=%s file=%s", inserted, country_code, source_file)
        return inserted

    def index_csv_epidemiology(
        self,
        file_path: str | Path,
        country_code: str,
        semantic_columns: list[str],
        group_summary_columns: list[str] | None = None,
    ) -> int:
        import pandas as pd

        df = pd.read_csv(file_path, low_memory=False)
        docs: list[str] = []
        for _, row in df.iterrows():
            parts = [f"{c}: {row[c]}" for c in semantic_columns if c in row.index and pd.notna(row[c])]
            if parts:
                docs.append(" | ".join(parts))

        if group_summary_columns and all(c in df.columns for c in group_summary_columns):
            summary = df.groupby(group_summary_columns).size().reset_index(name="case_count")
            for _, row in summary.iterrows():
                group_desc = " + ".join(f"{c}={row[c]}" for c in group_summary_columns)
                docs.append(
                    f"Epidemiological data for {country_code}: {group_desc} has "
                    f"{int(row.case_count)} reported cases in the surveillance system."
                )

        return self.index_text_chunks(
            docs, country_code, str(file_path), "epidemiology"
        )

    def index_clinical_guideline(
        self, file_path: str | Path, country_code: str, valid_until: str | None = None
    ) -> int:
        path = Path(file_path)
        if not path.exists():
            logger.warning("guideline_not_found: %s", path)
            return 0
        if path.suffix.lower() == ".pdf":
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            full = "\n".join(p.extract_text() or "" for p in reader.pages)
        else:
            full = path.read_text(encoding="utf-8", errors="replace")
        # Naive chunker (avoids langchain dependency at import time)
        chunks = self._chunk_text(full)
        return self.index_text_chunks(
            chunks, country_code, str(path), "clinical_guideline", valid_until
        )

    def index_pharmacopeia(self, file_path: str | Path, country_code: str) -> int:
        import pandas as pd

        path = Path(file_path)
        if path.suffix.lower() == ".csv":
            df = pd.read_csv(path)
            docs: list[str] = []
            for _, row in df.iterrows():
                docs.append(
                    f"Drug: {row.get('nombre_comercial', '')} | "
                    f"Active ingredient: {row.get('principio_activo', '')} | "
                    f"Dose: {row.get('dosis', '')} | "
                    f"Route: {row.get('via_administracion', '')} | "
                    f"Interactions: {row.get('interacciones', 'none reported')}"
                )
            return self.index_text_chunks(docs, country_code, str(path), "pharmacopeia")
        return self.index_clinical_guideline(path, country_code)

    @staticmethod
    def _chunk_text(text: str, size: int = 512, overlap: int = 64) -> list[str]:
        text = text.replace("\r\n", "\n")
        chunks: list[str] = []
        i = 0
        while i < len(text):
            chunks.append(text[i : i + size])
            i += size - overlap
        return chunks

    # ── Query API ──────────────────────────────────────────────────
    def query_rag(
        self,
        query: str,
        country_code: str,
        top_k: int = 5,
        doc_types: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Run a similarity search against the country-specific RAG collection.

        Falls back gracefully to `GL` (global) and finally to a synthetic
        empty result if the database is unavailable (e.g. skeleton bring-up
        without Postgres running).
        """
        try:
            query_vector = self.embedder.embed_query(query)
            doc_type_clause = ""
            params: list[Any] = [query_vector, country_code]
            if doc_types:
                placeholders = ",".join(["%s"] * len(doc_types))
                doc_type_clause = f" AND doc_type IN ({placeholders})"
                params += doc_types
            params += [query_vector, top_k]

            sql = f"""
                SELECT content, source_file, doc_type, country_code,
                       1 - (embedding <=> %s::vector) AS similarity_score
                FROM document_embeddings
                WHERE (country_code = %s OR country_code = 'GL')
                  AND (valid_until IS NULL OR valid_until >= CURRENT_DATE)
                  {doc_type_clause}
                ORDER BY embedding <=> %s::vector
                LIMIT %s
            """

            with self._connect() as conn, conn.cursor() as cur:
                cur.execute(sql, params)
                rows = cur.fetchall()
            return [
                {
                    "content": row[0],
                    "source": row[1],
                    "doc_type": row[2],
                    "country": row[3],
                    "score": float(row[4]) if row[4] is not None else 0.0,
                }
                for row in rows
            ]
        except Exception as exc:
            logger.warning("rag_query_failed_returning_empty: %s", exc)
            return []


_INDEXER: ClinicalDocumentIndexer | None = None


def get_indexer() -> ClinicalDocumentIndexer:
    global _INDEXER
    if _INDEXER is None:
        _INDEXER = ClinicalDocumentIndexer()
    return _INDEXER
