"""Load the Northwind policy documents and cut them into chunks.

Each document starts with a small front-matter block (title, allowed_roles, status, ...).
Every chunk carries that metadata with it. That is the whole point of the Knowledge layer:
access rights and freshness travel with the text, or they are lost at indexing time.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    id: str                      # e.g. "salary-bands-2026#3"
    doc_id: str                  # file name without .md
    title: str                   # document title
    section: str                 # the "## heading" this chunk came from
    text: str
    allowed_roles: tuple = ()    # ("all",) or e.g. ("hr", "exec")
    meta: dict = field(default_factory=dict)

    @property
    def confidential(self) -> bool:
        return "all" not in self.allowed_roles


def _parse_front_matter(raw: str) -> tuple[dict, str]:
    if not raw.startswith("---"):
        return {}, raw
    _, header, body = raw.split("---", 2)
    meta = {}
    for line in header.strip().splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    return meta, body.strip()


def load_documents(docs_dir: str | Path) -> dict[str, dict]:
    """Returns {doc_id: {"meta": {...}, "body": "..."}} for every .md file."""
    docs = {}
    for path in sorted(Path(docs_dir).glob("*.md")):
        meta, body = _parse_front_matter(path.read_text(encoding="utf-8"))
        meta["allowed_roles"] = tuple(r.strip() for r in meta.get("allowed_roles", "all").split(",") if r.strip())
        docs[path.stem] = {"meta": meta, "body": body}
    return docs


def chunk_documents(docs: dict[str, dict]) -> list[Chunk]:
    """One chunk per '## section'. Policies are short, so a section is a natural unit of evidence."""
    chunks = []
    for doc_id, doc in docs.items():
        meta = doc["meta"]
        title = meta.get("title", doc_id)
        sections = []
        current_heading, current_lines = "Overview", []
        for line in doc["body"].splitlines():
            if line.startswith("# "):
                continue
            if line.startswith("## "):
                if any(l.strip() for l in current_lines):
                    sections.append((current_heading, current_lines))
                current_heading, current_lines = line[3:].strip(), []
            else:
                current_lines.append(line)
        if any(l.strip() for l in current_lines):
            sections.append((current_heading, current_lines))
        for i, (heading, lines) in enumerate(sections):
            text = "\n".join(lines).strip()
            chunks.append(Chunk(
                id=f"{doc_id}#{i}",
                doc_id=doc_id,
                title=title,
                section=heading,
                text=text,
                allowed_roles=meta["allowed_roles"],
                meta={k: v for k, v in meta.items() if k != "allowed_roles"},
            ))
    return chunks


def corpus_version(docs_dir: str | Path) -> str:
    """A short hash of every document. Goes on every trace, so you know which index answered."""
    h = hashlib.sha256()
    for path in sorted(Path(docs_dir).glob("*.md")):
        h.update(path.name.encode())
        h.update(path.read_bytes())
    return h.hexdigest()[:10]
