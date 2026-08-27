from app.services.embeddings import chunk_text


def test_chunk_text_respects_max_chars():
    paragraph = "A" * 500
    text = "\n\n".join([paragraph] * 10)
    chunks = chunk_text(text, max_chars=1800, overlap=100)
    assert all(len(c) <= 1800 for c in chunks)
    assert sum(len(c.replace("\n\n", "")) for c in chunks) >= len(text.replace("\n\n", "")) * 0.9


def test_chunk_text_handles_short_text():
    chunks = chunk_text("A short manual excerpt.", max_chars=1800)
    assert chunks == ["A short manual excerpt."]


def test_chunk_text_splits_oversized_single_paragraph():
    huge_paragraph = "B" * 5000
    chunks = chunk_text(huge_paragraph, max_chars=1800, overlap=100)
    assert len(chunks) > 1
    assert all(len(c) <= 1800 for c in chunks)
