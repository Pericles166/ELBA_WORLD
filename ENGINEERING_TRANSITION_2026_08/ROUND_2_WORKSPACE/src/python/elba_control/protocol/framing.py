from __future__ import annotations

import io
import json
import struct
from typing import Any, BinaryIO

from elba_world_runtime.canonical_json import canonical_bytes

from . import MAX_FRAME_BYTES
from .errors import ControlError, FRAME_TOO_LARGE, MALFORMED_FRAME

_HEADER = struct.Struct(">I")


def encode_frame(message: dict[str, Any], *, max_bytes: int = MAX_FRAME_BYTES) -> bytes:
    try:
        payload = canonical_bytes(message)
    except (TypeError, ValueError, UnicodeError) as exc:
        raise ControlError(MALFORMED_FRAME) from exc
    if not payload or len(payload) > max_bytes:
        raise ControlError(FRAME_TOO_LARGE if len(payload) > max_bytes else MALFORMED_FRAME)
    return _HEADER.pack(len(payload)) + payload


def _read_exact(stream: BinaryIO, count: int) -> bytes:
    chunks: list[bytes] = []
    remaining = count
    while remaining:
        chunk = stream.read(remaining)
        if not chunk:
            raise EOFError("unexpected end of framed stream")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def decode_frame(stream: BinaryIO, *, max_bytes: int = MAX_FRAME_BYTES) -> dict[str, Any]:
    try:
        header = stream.read(_HEADER.size)
        if not header:
            raise EOFError("clean end of framed stream")
        if len(header) != _HEADER.size:
            raise ControlError(MALFORMED_FRAME)
        (length,) = _HEADER.unpack(header)
        if length == 0:
            raise ControlError(MALFORMED_FRAME)
        if length > max_bytes:
            raise ControlError(FRAME_TOO_LARGE)
        try:
            payload = _read_exact(stream, length)
        except EOFError as exc:
            raise ControlError(MALFORMED_FRAME) from exc
        value = json.loads(payload.decode("utf-8", "strict"))
        if not isinstance(value, dict):
            raise ControlError(MALFORMED_FRAME)
        return value
    except ControlError:
        raise
    except (UnicodeError, json.JSONDecodeError, struct.error) as exc:
        raise ControlError(MALFORMED_FRAME) from exc


def decode_bytes(data: bytes, *, max_bytes: int = MAX_FRAME_BYTES) -> dict[str, Any]:
    stream = io.BytesIO(data)
    value = decode_frame(stream, max_bytes=max_bytes)
    if stream.read(1):
        raise ControlError(MALFORMED_FRAME)
    return value


class FrameStreamReader:
    """Incremental decoder with bounded buffering for pipe transports."""

    def __init__(self, *, max_bytes: int = MAX_FRAME_BYTES) -> None:
        self._buffer = bytearray()
        self._max = max_bytes

    def feed(self, data: bytes) -> list[dict[str, Any]]:
        self._buffer.extend(data)
        result: list[dict[str, Any]] = []
        while len(self._buffer) >= _HEADER.size:
            (length,) = _HEADER.unpack(self._buffer[: _HEADER.size])
            if length == 0:
                self._buffer.clear()
                raise ControlError(MALFORMED_FRAME)
            if length > self._max:
                self._buffer.clear()
                raise ControlError(FRAME_TOO_LARGE)
            end = _HEADER.size + length
            if len(self._buffer) < end:
                break
            result.append(decode_bytes(bytes(self._buffer[:end]), max_bytes=self._max))
            del self._buffer[:end]
        if len(self._buffer) > self._max + _HEADER.size:
            self._buffer.clear()
            raise ControlError(FRAME_TOO_LARGE)
        return result
