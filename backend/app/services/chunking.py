"""Layout-aware text chunking.

Splits parsed document text into overlapping chunks that:
  * respect paragraph boundaries where possible,
  * target ~512 tokens (~2000 characters) per chunk,
  * carry ~50 tokens (~200 characters) of overlap between neighbours,
  * track originating page numbers and character offsets.

This module is pure Python (no heavy dependencies) so it is fully unit-testable.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# ~4 characters per token is a reasonable average for English legal prose.
CHARS_PER_TOKEN = 4
TARGET_TOKENS = 512
OVERLAP_TOKENS = 50
TARGET_CHARS = TARGET_TOKENS * CHARS_PER_TOKEN  # ~2048
OVERLAP_CHARS = OVERLAP_TOKENS * CHARS_PER_TOKEN  # ~200

# A page separator inserted between page texts when building the document body.
PAGE_SEPARATOR = "\n\n"

# Matches a "paragraph": a run of non-blank lines, stopping at a blank line.
_PARAGRAPH_RE = re.compile(r"\S[^\n]*(?:\n(?!\s*\n)[^\n]*)*")


@dataclass
class ParsedPage:
    """Text extracted from a single source page."""

    page_number: int
    text: str


@dataclass
class Chunk:
    """A single chunk produced by the chunker."""

    chunk_index: int
    content: str
    page_number: int
    start_char: int
    end_char: int
    token_estimate: int
    metadata: dict = field(default_factory=dict)


def estimate_tokens(text: str) -> int:
    """Rough token count estimate based on character length."""
    return max(1, len(text) // CHARS_PER_TOKEN)


def build_document_text(
    pages: list[ParsedPage],
) -> tuple[str, list[tuple[int, int, int]]]:
    """Concatenate page texts into one string.

    Returns the full text plus a list of ``(page_number, start, end)`` spans
    describing where each page's text lives within the concatenated string.
    """
    parts: list[str] = []
    page_spans: list[tuple[int, int, int]] = []
    cursor = 0
    for page in pages:
        text = page.text or ""
        start = cursor
        parts.append(text)
        cursor += len(text)
        page_spans.append((page.page_number, start, cursor))
        parts.append(PAGE_SEPARATOR)
        cursor += len(PAGE_SEPARATOR)
    return "".join(parts), page_spans


def _page_for_offset(offset: int, page_spans: list[tuple[int, int, int]]) -> int:
    """Return the page number whose span contains ``offset``."""
    for page_number, start, end in page_spans:
        if start <= offset < end:
            return page_number
    return page_spans[-1][0] if page_spans else 1


def _segment_spans(full_text: str, target_chars: int) -> list[tuple[int, int]]:
    """Split text into paragraph spans, hard-splitting paragraphs over target."""
    segments: list[tuple[int, int]] = []
    for match in _PARAGRAPH_RE.finditer(full_text):
        start, end = match.start(), match.end()
        if end - start <= target_chars:
            segments.append((start, end))
        else:
            pos = start
            while pos < end:
                segments.append((pos, min(pos + target_chars, end)))
                pos += target_chars
    return segments


def chunk_pages(
    pages: list[ParsedPage],
    target_chars: int = TARGET_CHARS,
    overlap_chars: int = OVERLAP_CHARS,
) -> list[Chunk]:
    """Chunk parsed pages into overlapping, paragraph-aware ``Chunk`` objects."""
    full_text, page_spans = build_document_text(pages)
    segments = _segment_spans(full_text, target_chars)
    if not segments:
        return []

    chunks: list[Chunk] = []
    index = 0
    i = 0
    n = len(segments)
    while i < n:
        core_start = segments[i][0]
        core_end = segments[i][1]
        j = i
        # Greedily pack following segments while staying within the target.
        while j + 1 < n and (segments[j + 1][1] - core_start) <= target_chars:
            j += 1
            core_end = segments[j][1]

        # Add overlap from the preceding text (except for the first chunk).
        start_char = core_start if index == 0 else max(0, core_start - overlap_chars)
        end_char = core_end
        content = full_text[start_char:end_char].strip()

        if content:
            chunks.append(
                Chunk(
                    chunk_index=index,
                    content=content,
                    page_number=_page_for_offset(core_start, page_spans),
                    start_char=start_char,
                    end_char=end_char,
                    token_estimate=estimate_tokens(content),
                    metadata={"char_length": len(content)},
                )
            )
            index += 1
        i = j + 1

    return chunks
