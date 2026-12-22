from docanswer.chunk import split


def test_short_page_is_one_chunk():
    chunks = split("Lumen Desk refunds a subscription within 14 days of payment.")
    assert chunks == ["Lumen Desk refunds a subscription within 14 days of payment."]


def test_long_page_overlaps():
    text = "a" * 800
    chunks = split(text, size=500, overlap=50)
    assert len(chunks) == 2
    assert chunks[0][-50:] == chunks[1][:50]