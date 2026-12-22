from app.db import fetch_body, init_db, save_body


def test_save_and_fetch():
    init_db()
    record_id = save_body("hello")
    assert fetch_body(record_id) == "hello"