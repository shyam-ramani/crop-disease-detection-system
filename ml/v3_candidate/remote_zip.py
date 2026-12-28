"""Read single files out of a ZIP on the web without downloading all of it (HTTP range requests)."""

import io
import time
import urllib.request

AGENT = {"User-Agent": "dataset-research-script"}


class WebFile(io.RawIOBase):
    """A web address that can be read like a file. `loaded` counts the bytes that really came over the network."""

    def __init__(self, url: str, block: int = 4 << 20):
        self.url, self.block, self.pos, self.loaded = url, block, 0, 0
        with urllib.request.urlopen(urllib.request.Request(url, headers={**AGENT, "Range": "bytes=0-0"}), timeout=60) as r:
            if r.status != 206:
                raise OSError("The server cannot send parts of a file.")
            self.size, self.url = int(r.headers["Content-Range"].rsplit("/", 1)[1]), r.geturl()
        self._start, self._data = 0, b""

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset + {0: 0, 1: self.pos, 2: self.size}[whence]
        return self.pos

    def _fetch(self, start, stop):
        for attempt in range(4):
            try:
                request = urllib.request.Request(self.url, headers={**AGENT, "Range": f"bytes={start}-{stop - 1}"})
                with urllib.request.urlopen(request, timeout=120) as r:
                    data = r.read()
                if len(data) == stop - start:
                    self.loaded += len(data)
                    return data
            except OSError:
                if attempt == 3:
                    raise
            time.sleep(2 * (attempt + 1))
        raise OSError("The server sent an incomplete part.")

    def readinto(self, buffer):
        n = min(len(buffer), self.size - self.pos)
        if n <= 0:
            return 0
        inside = self._start <= self.pos and self.pos + n <= self._start + len(self._data)
        if not inside:
            self._start = self.pos
            self._data = self._fetch(self.pos, min(self.size, self.pos + max(n, self.block)))
        at = self.pos - self._start
        buffer[:n] = self._data[at:at + n]
        self.pos += n
        return n
