"""Validation helpers for AI-generated text-cleanup results."""


def validate_cleanup_output(
    original: str,
    cleaned: str,
    protected_details: list[str] | None = None,
) -> list[str]:
    """Return validation errors found in a proposed cleaned-up message."""
    errors = []

    if not isinstance(original, str) or not original.strip():
        errors.append("Original text must not be empty.")

    if not isinstance(cleaned, str) or not cleaned.strip():
        errors.append("Cleaned-up text must not be empty.")
        return errors

    for detail in protected_details or []:
        if detail.casefold() not in cleaned.casefold():
            errors.append(f"Protected detail is missing: {detail}")

    return errors
