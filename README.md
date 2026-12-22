# DocAnswer

DocAnswer is a RAG support chatbot over the Lumen Desk handbook. It answers from the handbook pages, shows the page it used, and refuses when the documents do not contain the answer.

![DocAnswer cover](docs/cover.jpg)

## What a visitor can try

- Ask `How much is the Team plan each month?` The reply is `The Team plan is 40 USD a month.` and the Plans page opens beside it.
- Ask `What is the office dog's name?` The reply is `The documents do not contain that.` No handbook page is shown as the source.

![Team plan answer with the Plans page](docs/answer.jpg)

![Refusal when the handbook has no page](docs/refusal.jpg)

## Run it with Docker

Docker Desktop must be running. The first start downloads Postgres, Ollama, and the two local models, so it needs several gigabytes and a few minutes.

```bash
docker compose up --build
```

Open http://127.0.0.1:8000/

Stop it with `docker compose down`.

## Run it on this PC without Docker

Postgres with the `vector` extension, and Ollama with `nomic-embed-text` and `llama3.2`, must already be running.

```bash
copy .env.example .env
python -m pip install -r requirements.txt
python -m docanswer.ingest
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/

## How the answer is made

1. The handbook pages are split into chunks and stored in Postgres with pgvector.
2. The question is embedded with `nomic-embed-text`.
3. The closest pages are retrieved. If the closest page is not close enough, the app refuses and does not call the writer.
4. `llama3.2` writes a short answer only from those pages and returns the chunk id it used.

## Tests

```bash
python -m pytest
```

The database tests need the local Postgres database from `.env`.
