import unittest

from elba_control.protocol import MAX_FRAME_BYTES
from elba_control.protocol.errors import ControlError
from elba_control.protocol.framing import FrameStreamReader, decode_bytes, encode_frame
from elba_control.protocol.messages import canonical_bytes, sha256_json


class ProtocolFramingTest(unittest.TestCase):
    def test_normative_frame_limit_is_exactly_sixteen_mib(self):
        self.assertEqual(16 * 1024 * 1024, MAX_FRAME_BYTES)

    def test_utf8_roundtrip_and_oversize_rejection(self):
        self.assertEqual({"世界": 3}, decode_bytes(encode_frame({"世界": 3})))
        with self.assertRaises(ControlError):
            decode_bytes((9).to_bytes(4, "big") + b"{}", max_bytes=8)

    def test_shared_rfc8785_numeric_and_utf16_order_vector(self):
        value = {"\ue000": 1.0, "\U0001f600": 1e-7, "large": 1e20, "negativeZero": -0.0, "scientific": 1e21}
        self.assertEqual(
            "7b226c61726765223a3130303030303030303030303030303030303030302c226e656761746976655a65726f223a302c22736369656e7469666963223a31652b32312c22f09f9880223a31652d372c22ee8080223a317d",
            canonical_bytes(value).hex(),
        )
        self.assertEqual(
            "82cf90ff52fbc5aece4124f3d3efb1be565735dda845e3a7e6e8248db44d3bc5",
            sha256_json(value),
        )

    def test_truncated_frame_is_malformed_and_multiple_frames_are_individually_bounded(self):
        with self.assertRaises(ControlError) as truncated:
            decode_bytes((10).to_bytes(4, "big") + b"{}", max_bytes=16)
        self.assertEqual("MALFORMED_FRAME", truncated.exception.descriptor.reason_key)
        reader = FrameStreamReader(max_bytes=16)
        combined = encode_frame({"a": "1234"}, max_bytes=16) + encode_frame({"b": "5678"}, max_bytes=16)
        self.assertEqual([{"a": "1234"}, {"b": "5678"}], reader.feed(combined))


if __name__ == "__main__":
    unittest.main()
