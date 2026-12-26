"""Limits on use of the public endpoints, so that no one can make the site stop for everybody else.

- One network address may call an endpoint only so many times a minute.
- One address may use only so much computing time in an hour, over all endpoints together.
- All visitors together may use only so much in a minute and in a day. The free hosting plan allows 4 hours a
  month, and stops the site when they are used up, so being "busy" until later is the better failure.

Counts live in memory and are never stored or logged. Each running copy of the API counts separately,
and Vercel runs more copies when many requests arrive at once, so the shares here are small. A rule
in front of the API can count over all copies: docs/DEPLOYMENT_GUIDE.md.
"""

import ipaddress
import threading
import time
from collections import OrderedDict

from fastapi import HTTPException, Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from medhodya.errors import ApiError, ErrorCode

MAX_ADDRESSES = 10_000
MAX_BODY_BYTES = 64_000  # the longest honest request, a conversation with a chart, is under 10,000


class Meter:
    """Adds up amounts for each key over a fixed length of time."""

    def __init__(self, seconds: float, allowed: float) -> None:
        self.seconds, self.allowed = seconds, allowed
        self._used: OrderedDict[str, tuple[float, float]] = OrderedDict()

    def wait(self, key: str, amount: float, now: float) -> int:
        """0 if there is room for the amount, or the seconds until there is."""
        started, used = self._used.get(key, (now, 0.0))
        if now - started >= self.seconds or used + amount <= self.allowed:
            return 0
        return int(self.seconds - now + started) + 1

    def add(self, key: str, amount: float, now: float) -> None:
        started, used = self._used.get(key, (now, 0.0))
        if now - started >= self.seconds:
            started, used = now, 0.0
        self._used[key] = (started, used + amount)
        self._used.move_to_end(key)
        if len(self._used) > MAX_ADDRESSES:
            self._used.popitem(last=False)

    def clear(self) -> None:
        self._used.clear()


# Seconds of computing, as estimated by each endpoint. Many phones can share an address, so it is loose.
ONE_ADDRESS = Meter(3600, 60)
EVERYONE = (Meter(60, 20), Meter(86_400, 600))
_lock = threading.Lock()


def network(host: str) -> str:
    """One home or phone holds a whole /64 of IPv6 addresses, so those count as one."""
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host
    if isinstance(address, ipaddress.IPv4Address):
        return host
    if address.ipv4_mapped:
        return str(address.ipv4_mapped)
    return str(ipaddress.ip_network((address, 64), strict=False))


class Limit:
    """`work` is about how many seconds of computing one call takes."""

    def __init__(self, per_minute: int, work: float = 0.01) -> None:
        self.work = work
        self._calls = Meter(60, per_minute)

    def __call__(self, request: Request) -> None:
        address, now = network(request.client.host if request.client else "unknown"), time.monotonic()
        with _lock:
            wait = self._calls.wait(address, 1, now) or ONE_ADDRESS.wait(address, self.work, now)
            busy = 0 if wait else max(meter.wait("", self.work, now) for meter in EVERYONE)
            if not wait and not busy:
                self._calls.add(address, 1, now)
                for meter, key in ((ONE_ADDRESS, address), *((m, "") for m in EVERYONE)):
                    meter.add(key, self.work, now)
        if wait:
            raise ApiError(429, ErrorCode.too_many_requests, {"retry_after": wait})
        if busy:
            raise ApiError(503, ErrorCode.busy, {"retry_after": busy})


class BodyLimit:
    """Stops reading a request that is far larger than any page here sends."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        size = 0

        async def counted() -> Message:
            nonlocal size
            message = await receive()
            size += len(message.get("body", b""))
            if size > MAX_BODY_BYTES:
                raise HTTPException(413)
            return message

        await self.app(scope, counted if scope["type"] == "http" else receive, send)
