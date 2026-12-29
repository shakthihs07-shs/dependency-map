"""A small DNS client: MX, NS, A and TXT over UDP, with TCP when the answer is too long. Standard library only."""
import random
import socket
import struct

TYPES = {"A": 1, "NS": 2, "CNAME": 5, "PTR": 12, "MX": 15, "TXT": 16}
SERVERS = ["1.1.1.1", "8.8.8.8"]


class NoAnswer(Exception):
    """No server gave a usable answer. That is not the same as 'no such record'."""


def question(name, kind, number):
    labels = b"".join(bytes([len(l)]) + l for l in name.encode("idna").split(b"."))
    return struct.pack(">6H", number, 0x0100, 1, 0, 0, 0) + labels + b"\0" + struct.pack(">2H", TYPES[kind], 1)


def read_name(data, at):
    labels, end, jumps = [], None, 0
    while data[at]:
        if data[at] >= 0xC0:
            end = end or at + 2
            at = struct.unpack(">H", data[at:at + 2])[0] & 0x3FFF
            jumps += 1
            if jumps > 30:
                raise ValueError("looping name")
        else:
            labels.append(data[at + 1:at + 1 + data[at]].decode("latin-1"))
            at += 1 + data[at]
    return ".".join(labels).lower(), end or at + 1


def parse(data, kind):
    _, flags, questions, answers, _, _ = struct.unpack(">6H", data[:12])
    if flags & 15 == 3:
        return None  # the name does not exist
    if flags & 15:
        raise ValueError("server error")
    at, found = 12, []
    for _ in range(questions):
        at = read_name(data, at)[1] + 4
    for _ in range(answers):
        at = read_name(data, at)[1]
        code, _, _, size = struct.unpack(">2HIH", data[at:at + 10])
        at += 10
        if code == TYPES[kind]:
            if kind == "A":
                found.append(socket.inet_ntoa(data[at:at + 4]))
            elif kind == "MX":
                found.append((struct.unpack(">H", data[at:at + 2])[0], read_name(data, at + 2)[0]))
            elif kind == "TXT":
                text, i = b"", at
                while i < at + size:
                    text += data[i + 1:i + 1 + data[i]]
                    i += 1 + data[i]
                found.append(text.decode("latin-1"))
            else:
                found.append(read_name(data, at)[0])
        at += size
    return sorted(found)


def exactly(link, count):
    data = b""
    while len(data) < count:
        part = link.recv(count - len(data))
        if not part:
            raise OSError("connection closed")
        data += part
    return data


def ask(name, kind):
    """A list of records, [] if there are none, None if the name does not exist."""
    for attempt in range(6):
        server, number = SERVERS[attempt % 2], random.randrange(65536)
        packet = question(name, kind, number)
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as link:
                link.settimeout(2 + attempt)
                link.connect((server, 53))
                link.send(packet)
                data = link.recv(4096)
            if data[:2] != packet[:2]:
                continue
            if data[2] & 2:  # cut off: ask again over TCP
                with socket.create_connection((server, 53), timeout=5) as link:
                    link.sendall(struct.pack(">H", len(packet)) + packet)
                    data = exactly(link, struct.unpack(">H", exactly(link, 2))[0])
            return parse(data, kind)
        except (OSError, ValueError, IndexError, struct.error):
            continue
    raise NoAnswer(f"{kind} {name}")
