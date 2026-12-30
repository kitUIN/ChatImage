"""Status handshake for an already owned, loopback-only Minecraft server."""
import io
import json
import socket
import struct


def varint(value):
    result = bytearray()
    if not 0 <= value < 2**31:
        raise ValueError("Invalid packet size")
    while value >= 128:
        result.append(128 | (value & 127))
        value >>= 7
    result.append(value)
    return bytes(result)


def number(stream):
    value = 0
    for shift in range(0, 35, 7):
        part = stream.read(1)
        if not part:
            raise ValueError("Truncated server status")
        value |= (part[0] & 127) << shift
        if part[0] < 128:
            return value
    raise ValueError("Malformed server status length")


def read_status(stream):
    size = number(stream)
    if not 2 <= size <= 1048576:
        raise ValueError("Invalid server status size")
    packet = io.BytesIO(stream.read(size))
    if number(packet) != 0:
        raise ValueError("Unexpected status packet")
    length = number(packet)
    data = packet.read()
    if length != len(data) or packet.tell() != size:
        raise ValueError("Truncated server status payload")
    doc = json.loads(data)
    version = doc.get("version") if isinstance(doc, dict) else None
    if (not isinstance(version, dict) or not isinstance(version.get("name"), str)
            or not version["name"].strip() or type(version.get("protocol")) is not int):
        raise ValueError("Invalid server status version")
    return version


def query(port):
    host = b"127.0.0.1"
    handshake = b"\0" + varint(763) + varint(len(host)) + host + struct.pack(">HB", port, 1)
    with socket.create_connection((host.decode(), port), timeout=8) as sock:
        sock.sendall(varint(len(handshake)) + handshake + b"\1\0")
        with sock.makefile("rb") as stream:
            return read_status(stream)
