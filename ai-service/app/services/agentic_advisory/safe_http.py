"""The only way out of the advisory. GET over https to a fixed list of hosts, with limits on time and size.

The address is looked up once, checked, and then used for the connection, so a name cannot point to an internal machine.
Answers are data. Nothing in them is ever followed as an instruction.
"""

import http.client
import ipaddress
import socket
import ssl
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Callable, FrozenSet, Optional
from urllib.parse import urljoin, urlsplit

from app.services.agentic_advisory.configuration import HTTP_MAX_BYTES, HTTP_RETRIES, HTTP_TIMEOUT_SECONDS

_USER_AGENT = "agricultural-advisory-client/1.0"
_MAX_REDIRECTS = 2
# A name lookup has no time limit of its own, so it runs beside the request.
_lookups = ThreadPoolExecutor(max_workers=4, thread_name_prefix="advisory-dns")
_AGAIN = ("TIMEOUT", "SERVER_ERROR", "NOT_REACHED")


class FetchError(Exception):
    """Carries a fixed code only, never an address or an answer."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Answer:
    body: bytes
    content_type: str


def checked_host(url: str, allowed: FrozenSet[str]) -> str:
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise FetchError("ADDRESS_NOT_ALLOWED") from None
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or port not in (None, 443) or parts.username is not None or parts.password is not None or host not in allowed:
        raise FetchError("ADDRESS_NOT_ALLOWED")
    if any(ord(c) <= 32 or ord(c) >= 127 for c in url):
        raise FetchError("ADDRESS_NOT_ALLOWED")
    return host


def public_address(host: str) -> str:
    try:
        found = {row[4][0] for row in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    except OSError:
        raise FetchError("NOT_REACHED") from None
    addresses = [ipaddress.ip_address(a) for a in found]
    # One internal address is enough to refuse the name.
    if not addresses or any(not a.is_global or a.is_multicast for a in addresses):
        raise FetchError("ADDRESS_NOT_ALLOWED")
    return str(min(addresses, key=lambda a: a.version))


class _Pinned(http.client.HTTPSConnection):
    """Connects to the address that was checked, while the certificate must still match the name."""

    def __init__(self, host: str, address: str, timeout: float) -> None:
        self._tls = ssl.create_default_context()
        super().__init__(host, 443, timeout=timeout, context=self._tls)
        self._address = address

    def connect(self) -> None:
        plain = socket.create_connection((self._address, 443), self.timeout)
        self.sock = self._tls.wrap_socket(plain, server_hostname=self.host)


def _once(url: str, allowed: FrozenSet[str], deadline: float, cut: bool) -> Answer:
    for _ in range(_MAX_REDIRECTS + 1):
        host = checked_host(url, allowed)
        left = min(HTTP_TIMEOUT_SECONDS, deadline - time.monotonic())
        if left <= 0:
            raise FetchError("TIMEOUT")
        try:
            address = _lookups.submit(public_address, host).result(timeout=left)
        except TimeoutError:
            raise FetchError("TIMEOUT") from None
        connection = _Pinned(host, address, max(0.1, min(left, deadline - time.monotonic())))
        parts = urlsplit(url)
        try:
            connection.request("GET", (parts.path or "/") + (f"?{parts.query}" if parts.query else ""),
                               headers={"User-Agent": _USER_AGENT, "Accept-Encoding": "identity"})
            reply = connection.getresponse()
            if reply.status in (301, 302, 303, 307, 308):
                url = urljoin(url, reply.getheader("Location") or "")
                continue
            if reply.status == 429:
                raise FetchError("RATE_LIMITED")
            if reply.status in (404, 410):
                raise FetchError("NOT_FOUND")
            if reply.status >= 500:
                raise FetchError("SERVER_ERROR")
            if reply.status != 200:
                raise FetchError("REFUSED")
            body, end = b"", min(deadline, time.monotonic() + HTTP_TIMEOUT_SECONDS)
            while chunk := reply.read1(65536):
                body += chunk
                if len(body) > HTTP_MAX_BYTES:
                    if cut:
                        break
                    raise FetchError("TOO_LARGE")
                if time.monotonic() > end:
                    raise FetchError("TIMEOUT")
            return Answer(body[:HTTP_MAX_BYTES], (reply.getheader("Content-Type") or "").split(";")[0].strip().lower())
        except TimeoutError:
            raise FetchError("TIMEOUT") from None
        except (OSError, http.client.HTTPException, ValueError):
            raise FetchError("NOT_REACHED") from None
        finally:
            connection.close()
    raise FetchError("TOO_MANY_REDIRECTS")


def get(url: str, allowed: FrozenSet[str], deadline: float, cut: bool = False, sleep: Callable[[float], None] = time.sleep,
        once: Optional[Callable[..., Answer]] = None) -> Answer:
    """`cut` accepts the first part of a long answer. A refusal or a rate limit is never tried again."""
    attempt = 0
    while True:
        try:
            return (once or _once)(url, allowed, deadline, cut)
        except FetchError as exc:
            wait = 0.3 * 2 ** attempt
            if exc.code not in _AGAIN or attempt >= HTTP_RETRIES or time.monotonic() + wait >= deadline:
                raise
        sleep(wait)
        attempt += 1
