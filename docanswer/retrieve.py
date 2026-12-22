from docanswer.embed import embed
from docanswer.store import nearest

MAX_DISTANCE = 0.40


def retrieve(question: str):
    rows = nearest(embed(question))
    if not rows or rows[0][3] > MAX_DISTANCE:
        return []
    return rows