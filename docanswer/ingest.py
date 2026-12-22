from pathlib import Path

from docanswer.chunk import split
from docanswer.embed import embed_many
from docanswer.store import replace_chunks

DOCS = Path("data/docs")


def ingest() -> int:
    names = []
    bodies = []
    for path in sorted(DOCS.glob("*.md")):
        for body in split(path.read_text(encoding="utf-8")):
            names.append(path.name)
            bodies.append(body)
    vectors = embed_many(bodies)
    replace_chunks(list(zip(names, bodies, vectors)))
    return len(bodies)


if __name__ == "__main__":
    print(f"stored {ingest()} chunks")