"""A simple limit on how often one address may call the public endpoints.

Counts live in memory for a minute and are never stored or logged. Each running copy of the API counts
separately, which is enough to stop a runaway script; a wider defence belongs in front of the API.
"""

import threading
import time
from collections import OrderedDict

from fastapi import Request

from medhodya.errors import ApiError, ErrorCode

WINDOW_SECONDS = 60
MAX_ADDRESSES = 10_000


class Limit:
    def __init__(self, per_minute: int) -> None:
        self.per_minute = per_minute
        self._hits: OrderedDict[str, tuple[float, int]] = OrderedDict()
        self._lock = threading.Lock()

    def __call__(self, request: Request) -> None:
        address, now = request.client.host if request.client else "unknown", time.monotonic()
        with self._lock:
            started, hits = self._hits.get(address, (now, 0))
            if now - started >= WINDOW_SECONDS:
                started, hits = now, 0
            self._hits[address] = (started, hits + 1)
            self._hits.move_to_end(address)
            if len(self._hits) > MAX_ADDRESSES:
                self._hits.popitem(last=False)
        if hits >= self.per_minute:
            raise ApiError(
                429, ErrorCode.too_many_requests, {"retry_after": int(WINDOW_SECONDS - now + started) + 1}
            )
