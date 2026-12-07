"""Reusable validation rules for contracts."""


def ensure_valid_span(start_char: int, end_char: int) -> None:
    """Reject character spans whose end comes before their start."""
    if end_char < start_char:
        msg = f"end_char ({end_char}) must be >= start_char ({start_char})"
        raise ValueError(msg)
