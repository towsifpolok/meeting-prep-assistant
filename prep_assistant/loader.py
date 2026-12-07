"""Load markdown files and split them into sections."""

from dataclasses import dataclass, field
from pathlib import Path


class DocumentError(Exception):
    """Raised when a file is missing or not in the expected format."""


@dataclass
class Document:
    doc_id: str
    title: str
    path: Path
    sections: dict[str, list[str]] = field(default_factory=dict)

    @property
    def text(self) -> str:
        parts = [self.title]
        for heading, lines in self.sections.items():
            parts.append(heading)
            parts.extend(lines)
        return "\n".join(parts)


@dataclass
class Chunk:
    """One section of a document, used as a unit for search."""

    source: str  # e.g. "ai_use_policy.md#Human Review"
    text: str


def parse_markdown(path: Path) -> Document:
    if not path.exists():
        raise DocumentError(f"File not found: {path}")

    title = ""
    sections: dict[str, list[str]] = {}
    current = None

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current is not None:
            sections[current].append(line.lstrip("- ").strip())

    if not sections:
        raise DocumentError(f"No '## ' sections found in {path.name}")

    return Document(doc_id=path.stem, title=title, path=path, sections=sections)


def load_client(client_id: str, clients_dir: Path) -> Document:
    return parse_markdown(clients_dir / f"{client_id}.md")


def list_clients(clients_dir: Path) -> list[str]:
    return sorted(p.stem for p in clients_dir.glob("*.md"))


def load_chunks(folder: Path) -> list[Chunk]:
    chunks = []
    for path in sorted(folder.glob("*.md")):
        doc = parse_markdown(path)
        for heading, lines in doc.sections.items():
            body = " ".join(lines)
            chunks.append(Chunk(source=f"{path.name}#{heading}", text=f"{doc.title} - {heading}: {body}"))
    return chunks
