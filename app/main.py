from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.db import init_db
from docanswer.ask import ask

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
DOCS = ROOT / "data" / "docs"

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


class AskRequest(BaseModel):
    question: str


@app.post("/ask")
def ask_route(body: AskRequest):
    return ask(body.question)


@app.get("/")
def home():
    return FileResponse(WEB / "index.html")


@app.get("/handbook")
def handbook():
    pages = []
    for path in sorted(DOCS.glob("*.md")):
        pages.append(
            {
                "doc_name": path.name,
                "title": path.stem.replace("-", " ").title(),
                "body": path.read_text(encoding="utf-8").strip(),
            }
        )
    return pages


app.mount("/assets", StaticFiles(directory=WEB), name="assets")