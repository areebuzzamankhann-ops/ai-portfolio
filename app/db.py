import os

import psycopg
from dotenv import load_dotenv

load_dotenv()


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"])


def init_db():
    with connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS records (
                id SERIAL PRIMARY KEY,
                body TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_body(body: str) -> int:
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO records (body) VALUES (%s) RETURNING id",
            (body,),
        ).fetchone()
        conn.commit()
        return row[0]


def fetch_body(record_id: int):
    with connect() as conn:
        row = conn.execute(
            "SELECT body FROM records WHERE id = %s",
            (record_id,),
        ).fetchone()
        if row is None:
            return None
        return row[0]