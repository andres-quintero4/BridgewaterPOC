def to_str(value: bytes | str) -> str:
    """redis-py is typed as returning bytes | str; our clients return bytes."""
    return value.decode() if isinstance(value, bytes) else value
