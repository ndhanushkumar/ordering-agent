"""
Local FAISS-backed retrieval for knowledge markdown documents.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.setting import get_embeddings

KNOWLEDGE_DIR = Path(__file__).resolve().parent
INDEX_DIR = KNOWLEDGE_DIR / ".faiss_index"
MANIFEST_PATH = INDEX_DIR / "manifest.json"

_vector_store: FAISS | None = None


def _knowledge_files() -> list[Path]:
    files = sorted(KNOWLEDGE_DIR.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"No markdown files found in {KNOWLEDGE_DIR}")
    return files


def _extract_section(content: str) -> str:
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip()
    return "General"


def _build_manifest(files: list[Path]) -> dict[str, Any]:
    return {
        "files": [
            {
                "name": path.name,
                "size": path.stat().st_size,
                "mtime_ns": path.stat().st_mtime_ns,
            }
            for path in files
        ]
    }


def _load_manifest() -> dict[str, Any] | None:
    if not MANIFEST_PATH.exists():
        return None
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _save_manifest(manifest: dict[str, Any]) -> None:
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def _load_documents(files: list[Path]) -> list[Document]:
    documents: list[Document] = []
    for path in files:
        content = path.read_text(encoding="utf-8")
        documents.append(
            Document(
                page_content=content,
                metadata={
                    "source_file": path.name,
                    "section": _extract_section(content),
                },
            )
        )
    return documents


def _chunk_documents(documents: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
        separators=["\n## ", "\n### ", "\n\n", "\n", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    for idx, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = idx
    return chunks


def _build_and_persist_index(files: list[Path], manifest: dict[str, Any]) -> FAISS:
    documents = _load_documents(files)
    chunks = _chunk_documents(documents)
    vector_store = FAISS.from_documents(chunks, get_embeddings())
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(INDEX_DIR))
    _save_manifest(manifest)
    return vector_store


def _ensure_vector_store() -> FAISS:
    global _vector_store
    if _vector_store is not None:
        return _vector_store

    files = _knowledge_files()
    current_manifest = _build_manifest(files)
    indexed_manifest = _load_manifest()

    if INDEX_DIR.exists() and indexed_manifest == current_manifest:
        _vector_store = FAISS.load_local(
            str(INDEX_DIR),
            get_embeddings(),
            allow_dangerous_deserialization=True,
        )
        return _vector_store

    _vector_store = _build_and_persist_index(files, current_manifest)
    return _vector_store


def get_retriever(k: int = 4):
    vector_store = _ensure_vector_store()
    return vector_store.as_retriever(search_kwargs={"k": k})


def search(query: str, k: int = 4) -> list[dict[str, Any]]:
    vector_store = _ensure_vector_store()
    results = vector_store.similarity_search_with_score(query, k=k)
    matches: list[dict[str, Any]] = []
    for rank, (doc, score) in enumerate(results, start=1):
        snippet = " ".join(doc.page_content.split())
        matches.append(
            {
                "rank": rank,
                "source": doc.metadata.get("source_file", "unknown"),
                "section": doc.metadata.get("section", "General"),
                "chunk_id": doc.metadata.get("chunk_id"),
                "score": float(score),
                "snippet": snippet[:320],
            }
        )
    return matches

