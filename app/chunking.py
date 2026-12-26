"""Recursive, overlapping text chunker (the LangChain RecursiveCharacterTextSplitter
pattern, reimplemented standalone so this project has no LangChain dependency
for something this small): split on the first separator in `separators` that
keeps pieces under `chunk_size`, recursing into any piece still too big using
the next separator down, then stitch adjacent pieces back together up to
`chunk_size` with `chunk_overlap` characters repeated between consecutive
chunks so retrieval doesn't lose context at a chunk boundary."""

DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]


def _split_on(text: str, separators: list[str]) -> list[str]:
    if not separators:
        return [text]
    sep, rest = separators[0], separators[1:]
    if sep == "":
        return list(text)
    parts = text.split(sep)
    # Re-attach the separator (except after the very last part) so no text is lost.
    return [p + sep if i < len(parts) - 1 else p for i, p in enumerate(parts)]


def _recursive_split(text: str, chunk_size: int, separators: list[str]) -> list[str]:
    if len(text) <= chunk_size:
        return [text] if text else []
    pieces = _split_on(text, separators)
    if len(pieces) == 1 and separators:
        return _recursive_split(text, chunk_size, separators[1:])
    out: list[str] = []
    for piece in pieces:
        if len(piece) > chunk_size:
            out.extend(_recursive_split(piece, chunk_size, separators[1:] if len(separators) > 1 else separators))
        elif piece:
            out.append(piece)
    return out


def chunk_text(text: str, chunk_size: int = 800, chunk_overlap: int = 120,
               separators: list[str] | None = None) -> list[str]:
    """Returns overlapping chunks of `text`, each at most ~chunk_size chars,
    each (after the first) starting `chunk_overlap` chars before the previous
    chunk ended."""
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")
    text = text.strip()
    if not text:
        return []

    pieces = _recursive_split(text, chunk_size, separators or DEFAULT_SEPARATORS)

    # Merge small adjacent pieces up to chunk_size, carrying `chunk_overlap`
    # characters of trailing context into the next chunk.
    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if len(current) + len(piece) <= chunk_size:
            current += piece
        else:
            if current:
                chunks.append(current.strip())
            overlap_tail = current[-chunk_overlap:] if current else ""
            current = overlap_tail + piece
    if current.strip():
        chunks.append(current.strip())
    return chunks
