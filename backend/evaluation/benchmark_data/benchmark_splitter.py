"""Stratified development/test assignment of the benchmark RFPs (QUA-1-QUA-3 protocol)."""

import random
from collections import defaultdict
from collections.abc import Mapping
from typing import Final

DEV_SET: Final = "dev"
TEST_SET: Final = "test"


class BenchmarkSplitter:
    """Assigns RFPs to the development set (used to write client patterns and rules) or the test set.

    Clients are visited in a random order drawn from a fixed seed. A client with
    several RFPs gives `dev_per_client` of them to the development set, but always
    leaves at least one in the test set, so every client seen in development is also
    tested. A client with one RFP goes to the test set. The development set never
    exceeds `max_dev`. Only `random.random()` of a seeded generator is used, whose
    sequence is the same in every Python 3 version, so the split can be reproduced.
    Supports the QUA-1-QUA-3 benchmark protocol.
    """

    def __init__(self, seed: int, dev_per_client: int, max_dev: int) -> None:
        """Keep the seed and the two limits of the development set."""
        self._seed = seed
        self._dev_per_client = dev_per_client
        self._max_dev = max_dev

    def assign(self, client_by_rfp: Mapping[str, str]) -> dict[str, str]:
        """Return `dev` or `test` for every RFP id; the result depends only on the input and the seed."""
        rng = random.Random(self._seed)
        rfps_by_client: dict[str, list[str]] = defaultdict(list)
        for rfp_id in sorted(client_by_rfp):
            rfps_by_client[client_by_rfp[rfp_id]].append(rfp_id)
        client_rank = {client: rng.random() for client in sorted(rfps_by_client)}
        rfp_rank = {rfp_id: rng.random() for rfp_id in sorted(client_by_rfp)}
        development: set[str] = set()
        for client in sorted(rfps_by_client, key=client_rank.__getitem__):
            members = sorted(rfps_by_client[client], key=rfp_rank.__getitem__)
            quota = min(self._dev_per_client, len(members) - 1, self._max_dev - len(development))
            development.update(members[: max(quota, 0)])
        return {rfp_id: DEV_SET if rfp_id in development else TEST_SET for rfp_id in client_by_rfp}
