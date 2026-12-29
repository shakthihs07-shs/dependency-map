"""Read single files out of the federal energy register's 3.4 GB archive without downloading all of it."""
import io
import re
import urllib.request
import zipfile

PAGE = "https://www.marktstammdatenregister.de/MaStR/Datendownload"
AGENT = {"User-Agent": "dependency-map"}


class Remote(io.RawIOBase):
    def __init__(self, url):
        self.url, self.position = url, 0
        with urllib.request.urlopen(urllib.request.Request(url, headers={**AGENT, "Range": "bytes=0-0"}), timeout=30) as reply:
            self.size = int(reply.headers["Content-Range"].rsplit("/", 1)[1])

    def readable(self):
        return True

    seekable = readable

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        self.position = offset + (0, self.position, self.size)[whence]
        return self.position

    def readinto(self, buffer):
        if self.position >= self.size:
            return 0
        end = min(self.size, self.position + len(buffer)) - 1
        request = urllib.request.Request(self.url, headers={**AGENT, "Range": f"bytes={self.position}-{end}"})
        with urllib.request.urlopen(request, timeout=60) as reply:
            data = reply.read()
        buffer[: len(data)] = data
        self.position += len(data)
        return len(data)


def newest():
    with urllib.request.urlopen(urllib.request.Request(PAGE, headers=AGENT), timeout=30) as reply:
        return re.search(r"https://[^\"]*/Gesamtdatenexport_\d+[^\"]*\.zip", reply.read().decode("utf-8", "replace"))[0]


def read(url, name):
    """The text of one file in the archive."""
    with zipfile.ZipFile(io.BufferedReader(Remote(url), 1 << 20)) as archive:
        return archive.read(name).decode("utf-16")


def records(text, tag):
    """Each <tag>...</tag> as a dictionary of its simple fields."""
    for body in re.findall(rf"<{tag}>(.*?)</{tag}>", text, re.S):
        yield dict(re.findall(r"<(\w+)>([^<]*)</\1>", body))
