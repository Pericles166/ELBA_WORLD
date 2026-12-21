"""Versioned local protocol implementation."""

PROTOCOL_VERSION = "3.0"
MAX_FRAME_BYTES = 16 * 1024 * 1024

__all__ = ["PROTOCOL_VERSION", "MAX_FRAME_BYTES"]
