import re


def split_text(
    text: str,
    chunk_size: int = 800,
    overlap: int = 150
) -> list[str]:

    # Remove unnecessary spaces and line breaks
    text = re.sub(r"\s+", " ", text).strip()

    chunks = []
    start = 0

    while start < len(text):

        end = min(start + chunk_size, len(text))

        # Try to end at a word boundary
        if end < len(text):
            boundary = text.rfind(
                " ",
                start + int(chunk_size * 0.7),
                end
            )

            if boundary != -1:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        # Move backwards to preserve overlapping text
        start = max(end - overlap, start + 1)

    return chunks


def create_document_chunks(
    extracted_pages: list[dict]
) -> list[dict]:

    all_chunks = []

    for page in extracted_pages:

        page_number = page["pageNumber"]
        page_text = page.get("text", "")

        page_chunks = split_text(page_text)

        for chunk_text in page_chunks:

            all_chunks.append({
                "chunkIndex": len(all_chunks),
                "pageNumber": page_number,
                "text": chunk_text,
                "charCount": len(chunk_text)
            })

    return all_chunks