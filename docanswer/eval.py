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