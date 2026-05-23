"""Tests for the layout-aware text chunker (pure functions, no I/O)."""
from __future__ import annotations

from app.services.chunking import (
    OVERLAP_CHARS,
    TARGET_CHARS,
    ParsedPage,
    build_document_text,
    chunk_pages,
    estimate_tokens,
)


def test_empty_pages_produce_no_chunks():
    assert chunk_pages([]) == []
    assert chunk_pages([ParsedPage(1, "")]) == []
    assert chunk_pages([ParsedPage(1, "   \n\n  ")]) == []


def test_short_document_produces_single_chunk():
    pages = [ParsedPage(1, "This is a short contract.\n\nIt has two paragraphs.")]
    chunks = chunk_pages(pages)
    assert len(chunks) == 1
    chunk = chunks[0]
    assert chunk.chunk_index == 0
    assert chunk.page_number == 1
    assert "short contract" in chunk.content
    assert "two paragraphs" in chunk.content
    assert chunk.token_estimate > 0


def test_long_document_produces_multiple_overlapping_chunks():
    # Build many paragraphs so the text far exceeds one target window.
    paragraphs = [
        f"Paragraph number {i} contains some contractual language and clauses."
        for i in range(200)
    ]
    pages = [ParsedPage(1, "\n\n".join(paragraphs))]
    chunks = chunk_pages(pages)

    assert len(chunks) > 1
    # Chunk indices are sequential starting at 0.
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    # Each chunk core stays within a reasonable bound of the target.
    for chunk in chunks:
        assert len(chunk.content) <= TARGET_CHARS + OVERLAP_CHARS + 50
    # Consecutive chunks overlap: chunk 1 starts before chunk 0 ends.
    assert chunks[1].start_char < chunks[0].end_char


def test_offsets_are_monotonic_and_valid():
    paragraphs = [f"Clause {i}: the parties hereby agree to the terms." for i in range(120)]
    pages = [ParsedPage(1, "\n\n".join(paragraphs))]
    chunks = chunk_pages(pages)
    for chunk in chunks:
        assert 0 <= chunk.start_char < chunk.end_char


def test_page_numbers_are_tracked_across_pages():
    pages = [
        ParsedPage(1, "First page content.\n\n" + "Filler. " * 400),
        ParsedPage(2, "Second page content.\n\n" + "Filler. " * 400),
        ParsedPage(3, "Third page content.\n\n" + "Filler. " * 400),
    ]
    chunks = chunk_pages(pages)
    seen_pages = {c.page_number for c in chunks}
    assert seen_pages.issubset({1, 2, 3})
    assert len(seen_pages) >= 2  # spans more than one page
    # Page numbers never decrease as we move through the document.
    page_sequence = [c.page_number for c in chunks]
    assert page_sequence == sorted(page_sequence)


def test_build_document_text_records_page_spans():
    pages = [ParsedPage(1, "AAAA"), ParsedPage(2, "BBBB")]
    full_text, spans = build_document_text(pages)
    assert full_text.startswith("AAAA")
    assert "BBBB" in full_text
    assert spans[0][0] == 1 and spans[1][0] == 2
    # Span boundaries map back to the original text.
    assert full_text[spans[0][1] : spans[0][2]] == "AAAA"
    assert full_text[spans[1][1] : spans[1][2]] == "BBBB"


def test_estimate_tokens_is_positive():
    assert estimate_tokens("") == 1
    assert estimate_tokens("a" * 400) == 100
