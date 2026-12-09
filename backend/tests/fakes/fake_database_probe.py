"""Test double of the Database reachability probe."""


class FakeDatabaseProbe:
    """Answers is_reachable with a fixed value."""

    def __init__(self, is_up: bool) -> None:
        """Keep the state to report."""
        self._is_up = is_up

    def is_reachable(self) -> bool:
        """Return the configured state."""
        return self._is_up
