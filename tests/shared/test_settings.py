import pytest
from pydantic import ValidationError

from app.shared.settings import Settings


def test_claim_idle_time_must_exceed_the_job_time_limit() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, claim_idle_ms=100_000, job_timeout_seconds=120)


def test_defaults_are_consistent() -> None:
    s = Settings(_env_file=None)
    assert s.claim_idle_ms > s.job_timeout_seconds * 1000
