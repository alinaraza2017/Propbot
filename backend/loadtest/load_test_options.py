"""How the PER-4 load test applies its load."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LoadTestOptions:
    """How the load is applied."""

    base_url: str
    validation_rounds: int
    login_batch_size: int
    login_batch_pause_seconds: float
    is_tls_verified: bool
