class LlmError(Exception):
    """An LLM provider call failed. Messages are safe to surface; details are chained."""
