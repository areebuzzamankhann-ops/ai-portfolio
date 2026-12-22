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
                embedding vector(768) NOT NULL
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