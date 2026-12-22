# Day 2 — DocAnswer

You type every file. This document is the guide.

Lumen Desk is a made-up software company. You are building a question box for its written rules. A customer types a question and gets an answer taken from those pages, with the page named. If the pages never mention the topic, the box says it does not know.

A customer who already paid asks “How much is the Team plan each month?” The box answers “40 USD a month” and shows the plans page. If they ask “What is the office dog’s name?” and no page mentions a dog, the box refuses. Prices, dates, and policies come from the pages. The model only writes the sentence.

You are building it because clients hire for “answer questions from our documents.” Lumen Desk is the sample handbook. A real client swaps in their own pages.

## What each concept solves

- **Token.** Calls are billed and limited by small pieces of text. Counting them is how you keep a reply cheap and inside the size limit.
- **Attention.** The model weighs the text already in the call while it writes. The right page has to be in that text.
- **Context window.** One call holds a fixed amount of text. You send the matching page, because the whole handbook does not fit and extra pages crowd out the useful one.
- **Chunk.** A long handbook is stored as short passages so one fact can be returned and still fit in the call.
- **Embedding.** A question and a page become lists of numbers that stand for meaning, so different wording can still match.
- **Vector search.** Those lists live in Postgres and the closest page comes back without reading every page. The index is what keeps that lookup usable when a client has thousands of pages.
- **Distance cutoff.** A weak match is dropped before the paid call, which saves tokens and stops a vague page from becoming a firm answer.
- **RAG.** The model was not trained on this handbook. You fetch the pages at question time and put them in the call.
- **Prompt.** The rules live in a file the call loads every time, so a rule change is something you can review.
- **Structured output.** The model returns a fixed JSON shape, so the route can read the sentence and the page id and reject a bad reply.
- **Eval.** A fixed set of questions with known pages is the regression test for the lookup.

## Before any new file

pgvector is not part of the PostgreSQL 19 installer. Visual Studio 2022 with the C++ tools is already on this PC.

1. Press the Windows key, type **x64 Native Tools Command Prompt for VS 2022**, and choose **Run as administrator**.
2. Run:

```cmd
set "PGROOT=C:\Program Files\PostgreSQL\19"
cd %TEMP%
git clone --branch v0.8.7 https://github.com/pgvector/pgvector.git
cd pgvector
nmake /F Makefile.win
nmake /F Makefile.win install
```

3. In pgAdmin, connect to the `aiportfolio` database, open the Query Tool, and run:

```sql
CREATE EXTENSION vector;
```

`SELECT extversion FROM pg_extension WHERE extname = 'vector';` should return a version. If it says the `vector` library cannot be loaded, restart the `postgresql-x64-19` service and run the statement again.

Create an OpenAI API key at https://platform.openai.com/api-keys and add it to `.env`:

```text
OPENAI_API_KEY=sk-your-key
```

Then:

```powershell
python -m pip install openai
```

Add `openai` as a new line in `requirements.txt`. The embedding and chat calls for these short pages stay well under a dollar.

## The handbook

Create `data\docs` and put one fact in each file.

`support-hours.md`

```text
Lumen Desk support hours are Monday to Friday, 09:00 to 17:00 Pakistan time. Support is closed on Sunday.
```

`refunds.md`

```text
Lumen Desk refunds a subscription within 14 days of payment. A downloaded source package is not refundable.
```

`password-reset.md`

```text
A Lumen Desk password reset link expires 30 minutes after it is sent. Ask for a new link after that.
```

`plans.md`

```text
Lumen Desk plans are Starter at 15 USD a month, Team at 40 USD a month, and Business at 90 USD a month.
```

`data-retention.md`

```text
Lumen Desk keeps backups for 30 days. A deleted account is purged 7 days after the deletion request.
```

`sla.md`

```text
Lumen Desk targets 99.5 percent uptime each month. If uptime is missed, the credit is 10 percent of that month's fee.
```

`security.md`

```text
Single sign-on is included on the Lumen Desk Business plan only. Every admin must turn on multi-factor authentication.
```

`onboarding.md`

```text
A new Lumen Desk customer gets a kickoff call within 3 business days of the first payment.
```

`invoices.md`

```text
Lumen Desk sends invoices on the 1st of the month. Payment is due in 15 days. The late fee is 2 percent.
```

`contacts.md`

```text
Email support@lumendesk.example for product help and billing@lumendesk.example for invoices. Lumen Desk does not offer phone support.
```

Create `data\eval.jsonl`. One question per line.

```json
{"question": "What time does support close on a weekday?", "doc": "support-hours.md"}
{"question": "Is support open on Sunday?", "doc": "support-hours.md"}
{"question": "How many days do I have to ask for a refund?", "doc": "refunds.md"}
{"question": "Can I get a refund after downloading the source package?", "doc": "refunds.md"}
{"question": "How long does a password reset link last?", "doc": "password-reset.md"}
{"question": "How much is the Team plan each month?", "doc": "plans.md"}
{"question": "Which plan costs 90 USD a month?", "doc": "plans.md"}
{"question": "How long are backups kept?", "doc": "data-retention.md"}
{"question": "When is a deleted account purged?", "doc": "data-retention.md"}
{"question": "What uptime does Lumen Desk target?", "doc": "sla.md"}
{"question": "What credit do I get if uptime is missed?", "doc": "sla.md"}
{"question": "Which plan includes single sign-on?", "doc": "security.md"}
{"question": "How soon is the kickoff call?", "doc": "onboarding.md"}
{"question": "What is the late fee on an invoice?", "doc": "invoices.md"}
{"question": "Which email handles invoices?", "doc": "contacts.md"}
```

## Code

Create the package `docanswer` with an empty `__init__.py`.

`docanswer\chunk.py` cuts a page into passages. These ten pages are shorter than 500 characters, so each page stays one chunk. The overlap exists for a longer page.

```python
def split(text: str, size: int = 500, overlap: int = 50) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = end - overlap
    return chunks
```

`tests\test_chunk.py` checks the splitter without an API key.

```python
from docanswer.chunk import split


def test_short_page_is_one_chunk():
    chunks = split("Lumen Desk refunds a subscription within 14 days of payment.")
    assert chunks == ["Lumen Desk refunds a subscription within 14 days of payment."]


def test_long_page_overlaps():
    text = "a" * 800
    chunks = split(text, size=500, overlap=50)
    assert len(chunks) == 2
    assert chunks[0][-50:] == chunks[1][:50]
```

Run `python -m pytest tests/test_chunk.py` before you call OpenAI.

`docanswer\embed.py` turns text into the number list. `text-embedding-3-small` returns 1,536 numbers.

```python
from openai import OpenAI

client = OpenAI()
MODEL = "text-embedding-3-small"


def embed_many(texts: list[str]) -> list[list[float]]:
    response = client.embeddings.create(model=MODEL, input=texts)
    ordered = sorted(response.data, key=lambda item: item.index)
    return [item.embedding for item in ordered]


def embed(text: str) -> list[float]:
    return embed_many([text])[0]
```

`docanswer\store.py` saves those lists in Postgres. Distance `0` means the same meaning. A larger distance means a weaker match.

```python
from app.db import connect


def to_vector(values: list[float]) -> str:
    return "[" + ",".join(str(value) for value in values) + "]"


def init_chunks():
    with connect() as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chunks (
                id SERIAL PRIMARY KEY,
                doc_name TEXT NOT NULL,
                body TEXT NOT NULL,
                embedding vector(1536) NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS chunks_embedding_idx
            ON chunks USING hnsw (embedding vector_cosine_ops)
            """
        )
        conn.commit()


def replace_chunks(rows: list[tuple[str, str, list[float]]]):
    init_chunks()
    with connect() as conn:
        conn.execute("DELETE FROM chunks")
        for doc_name, body, embedding in rows:
            conn.execute(
                "INSERT INTO chunks (doc_name, body, embedding) VALUES (%s, %s, %s::vector)",
                (doc_name, body, to_vector(embedding)),
            )
        conn.commit()


def nearest(embedding: list[float], limit: int = 4):
    vector = to_vector(embedding)
    with connect() as conn:
        return conn.execute(
            """
            SELECT id, doc_name, body, embedding <=> %s::vector AS distance
            FROM chunks
            ORDER BY embedding <=> %s::vector
            LIMIT %s
            """,
            (vector, vector, limit),
        ).fetchall()
```

`docanswer\ingest.py` reads the ten pages, embeds them, and replaces the rows. Running it again clears the old rows first.

```python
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
```

From `C:\AI\Projects\ai-portfolio`:

```powershell
python -m docanswer.ingest
```

You should see `stored 10 chunks`. In pgAdmin, open `aiportfolio → Schemas → public → Tables → chunks`. Ten rows, each with a `doc_name`, a body, and an embedding.

`docanswer\retrieve.py` keeps the closest four chunks. If the closest distance is above `0.50`, it returns nothing.

```python
from docanswer.embed import embed
from docanswer.store import nearest

MAX_DISTANCE = 0.50


def retrieve(question: str):
    rows = nearest(embed(question))
    if not rows or rows[0][3] > MAX_DISTANCE:
        return []
    return rows
```

`prompts\answer_v1.txt`

```text
You answer questions about Lumen Desk using only the passages.
Return a JSON object with two keys:
- answer: one or two sentences drawn only from the passages
- chunk_id: the id of the passage you used

Passages:
{passages}
```

`docanswer\ask.py` refuses before any chat call when retrieval returns nothing. When the model names a chunk id that was not retrieved, the reply is refused too. The sources on a good reply are the rows Postgres returned.

```python
import json
from pathlib import Path

from openai import OpenAI
from pydantic import BaseModel

from docanswer.retrieve import retrieve

client = OpenAI()
PROMPT = Path("prompts/answer_v1.txt").read_text(encoding="utf-8")


class ModelAnswer(BaseModel):
    answer: str
    chunk_id: int


def ask(question: str) -> dict:
    rows = retrieve(question)
    if not rows:
        return {
            "answer": "The documents do not contain that.",
            "sources": [],
            "refused": True,
        }
    passages = "\n\n".join(
        f"[id={row[0]} doc={row[1]}]\n{row[2]}" for row in rows
    )
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": PROMPT.format(passages=passages)},
            {"role": "user", "content": question},
        ],
    )
    parsed = ModelAnswer.model_validate(json.loads(response.choices[0].message.content))
    allowed = {row[0] for row in rows}
    if parsed.chunk_id not in allowed:
        return {
            "answer": "The documents do not contain that.",
            "sources": [],
            "refused": True,
        }
    return {
        "answer": parsed.answer,
        "sources": [
            {"chunk_id": row[0], "doc_name": row[1]} for row in rows
        ],
        "refused": False,
    }
```

Add this to `app\main.py`, under the health route:

```python
from pydantic import BaseModel

from docanswer.ask import ask


class AskRequest(BaseModel):
    question: str


@app.post("/ask")
def ask_route(body: AskRequest):
    return ask(body.question)
```

`docanswer\eval.py` scores the lookup. A hit means the closest page is the expected page. The chat model is not part of this score.

```python
import json
from pathlib import Path

from docanswer.retrieve import retrieve

EVAL = Path("data/eval.jsonl")


def main():
    hits = 0
    total = 0
    for line in EVAL.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        total += 1
        rows = retrieve(item["question"])
        found = rows[0][1] if rows else None
        ok = found == item["doc"]
        hits += int(ok)
        mark = "hit" if ok else "miss"
        print(f"{mark}  expected {item['doc']}  got {found}")
    print(f"retrieval {hits}/{total}")
    if hits < 12:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
```

Run:

```powershell
python -m docanswer.eval
```

On a miss, read the expected page and the page it found. Make one sentence more specific, then run `python -m docanswer.ingest` again. Change `MAX_DISTANCE` only after a miss shows the right page was found and then rejected as too far.

Add this note to `README.md`:

```markdown
## Tokens, attention, and the context window

A token is a piece of text, smaller than a sentence. Attention is how the model weighs earlier tokens while it writes the next one. The context window is the token limit of one call. DocAnswer chunks a page at about 500 characters, retrieves the closest 4 chunks, and sends only those. The distance cutoff is 0.50. The eval must reach at least 12 of 15 before this project is done.
```

## See it

```powershell
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs. Call `POST /ask` with:

```json
{"question": "How much is the Team plan each month?"}
```

`refused` is false, the answer mentions 40 USD, and the sources include `plans.md`.

Call it again with:

```json
{"question": "What is the office dog's name?"}
```

`refused` is true and `sources` is empty.

## Done when

- `CREATE EXTENSION vector` succeeds in `aiportfolio`.
- `python -m docanswer.ingest` stores 10 chunks.
- `python -m pytest` still passes, including the two chunk tests.
- `python -m docanswer.eval` prints at least 12/15.
- The Team-plan question returns a source. The office-dog question is refused.

Day 3 is ToolGraph. The same lookup becomes a tool the model can call, and a second tool saves a row.
