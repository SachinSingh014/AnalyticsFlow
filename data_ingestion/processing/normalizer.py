def normalize_text(text: str) -> str:
    """Normalizes text by stripping excessive whitespace and cleaning up."""
    if not text:
        return ""
    # Replace multiple spaces with a single space
    import re
    text = re.sub(r'\s+', ' ', text)
    return text.strip()
