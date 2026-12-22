import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel

from docanswer.retrieve import retrieve

load_dotenv()
client = OpenAI(
    base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
    api_key=os.environ.get("OLLAMA_API_KEY", "ollama"),
)
CHAT_MODEL = os.environ.get("CHAT_MODEL", "llama3.2")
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
        model=CHAT_MODEL,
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
            {"chunk_id": row[0], "doc_name": row[1], "body": row[2]} for row in rows
        ],
        "cited_chunk_id": parsed.chunk_id,
        "refused": False,
    }