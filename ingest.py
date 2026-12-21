"""Build a persistent dense vector store and source-aware Markdown chunks."""
from __future__ import annotations
import argparse
from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from text_utils import tokenize

ROOT = Path(__file__).resolve().parent
DEFAULT_DOCS = ROOT / "policies"
DEFAULT_INDEX = ROOT / "index"
PUBLIC_REFERENCES = {
    "reference_airflow_troubleshooting.md": "https://airflow.apache.org/docs/apache-airflow/stable/troubleshooting.html",
    "reference_databricks_billing.md": "https://docs.databricks.com/aws/en/admin/system-tables/billing",
}
DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

@dataclass(frozen=True)
class Passage:
    line: int
    text: str

@dataclass
class Chunk:
    id: str
    source: str
    title: str
    section: str
    passages: list[Passage]

    @property
    def text(self) -> str:
        return f"{self.title}\n{self.section}\n" + "\n".join(p.text for p in self.passages)

def read_sections(path: Path):
    title, section = path.stem, "Overview"
    passages = []
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if line.startswith("# "):
            if passages:
                yield title, section, passages
                passages = []
            title = line[2:].strip()
        elif line.startswith("## "):
            if passages:
                yield title, section, passages
                passages = []
            section = line[3:].strip()
        elif line and not line.startswith("#"):
            passages.append(Passage(number, line.removeprefix("- ").strip()))
    if passages:
        yield title, section, passages

class PolicyLoader(BaseLoader):
    """Keep each heading and the original Markdown line numbers together."""
    def __init__(self, path):
        self.path = path

    def lazy_load(self):
        for title, section, passages in read_sections(self.path):
            yield Document(page_content="\n".join(p.text for p in passages),
                           metadata={"title": title, "section": section,
                                     "lines": [p.line for p in passages]})


def chunk_documents(docs: Path, size: int = 64, overlap: int = 18) -> list[Chunk]:
    if not 0 <= overlap < size:
        raise ValueError("Require 0 <= overlap < chunk size.")
    # Only split at passage boundaries so a citation always identifies a full line.
    splitter = RecursiveCharacterTextSplitter(
        separators=["\n"], keep_separator=False, chunk_size=size,
        chunk_overlap=overlap, length_function=lambda text: len(text.split()))
    output = []
    for path in sorted(docs.glob("*.md")):
        count = 0
        for doc in PolicyLoader(path).lazy_load():
            lines = doc.page_content.splitlines()
            start = 0
            for part in splitter.split_text(doc.page_content):
                body = part.splitlines()
                while lines[start:start+len(body)] != body:
                    start += 1
                    if start >= len(lines):
                        raise ValueError(f"Cannot trace passage to {path.name}")
                passages = [Passage(doc.metadata["lines"][start+i], text)
                            for i, text in enumerate(body)]
                count += 1
                output.append(Chunk(f"{path.stem}:{count:03d}", path.name,
                                    doc.metadata["title"], doc.metadata["section"], passages))
                start += 1
    if not output:
        raise ValueError(f"No Markdown content found in {docs}")
    return output

def unit_norm(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)

def fit_lsa(texts: list[str], dims=48):
    """TF-IDF + truncated SVD (dense latent-semantic embeddings, fully local)."""
    bags = [Counter(tokenize(t)) for t in texts]
    vocab = sorted(set().union(*(set(b) for b in bags)))
    if not vocab:
        raise ValueError("Cannot embed empty vocabulary.")
    df = np.array([sum(t in bag for bag in bags) for t in vocab])
    idf = np.log((1 + len(texts)) / (1 + df)) + 1
    matrix = np.array([[np.log1p(bag[t]) for t in vocab] for bag in bags]) * idf
    _, _, vt = np.linalg.svd(unit_norm(matrix), full_matrices=False)
    basis = vt[:min(dims, len(vt))].astype("float32")
    embeddings = unit_norm(unit_norm(matrix) @ basis.T).astype("float32")
    return vocab, idf.astype("float32"), basis, embeddings

def build_index(docs=DEFAULT_DOCS, index_dir=DEFAULT_INDEX, backend="lsa",
                model=DEFAULT_MODEL, size=64, overlap=18):
    docs, index_dir = Path(docs), Path(index_dir)
    chunks = chunk_documents(docs, size, overlap)
    texts = [c.text for c in chunks]
    vocab = []
    if backend == "lsa":
        vocab, idf, basis, vectors = fit_lsa(texts)
    elif backend == "st":
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError("Install requirements-ml.txt for pretrained embeddings.") from exc
        encoder = SentenceTransformer(model)
        vectors = encoder.encode(texts, normalize_embeddings=True, convert_to_numpy=True,
                                 show_progress_bar=True).astype("float32")
        idf, basis = np.array([]), np.array([])
    else:
        raise ValueError(f"Unknown embedding backend: {backend}")
    index_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": 1, "backend": backend, "embedding_model": model if backend == "st" else "TF-IDF + truncated SVD",
        "chunk_size_words": size, "overlap_words_target": overlap, "vocabulary": vocab,
        "source_hashes": {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(docs.glob("*.md"))},
        "chunks": [asdict(c) for c in chunks],
    }
    np.savez_compressed(index_dir / "vectors.npz", vectors=vectors, idf=idf, basis=basis)
    (index_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Indexed {len(manifest['source_hashes'])} documents / {len(chunks)} chunks / {vectors.shape[1]} dense dimensions ({backend}).")
    return manifest

def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--docs", type=Path, default=DEFAULT_DOCS)
    p.add_argument("--index-dir", type=Path, default=DEFAULT_INDEX)
    p.add_argument("--backend", choices=["lsa","st"], default="lsa")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--size", type=int, default=64)
    p.add_argument("--overlap", type=int, default=18)
    return p

if __name__ == "__main__":
    a = parser().parse_args()
    build_index(a.docs, a.index_dir, a.backend, a.model, a.size, a.overlap)
