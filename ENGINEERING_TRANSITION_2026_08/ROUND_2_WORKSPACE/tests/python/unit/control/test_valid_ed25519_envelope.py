import base64
import unittest

from elba_control.security.signatures import signing_message, verify_ed25519
from elba_world_runtime.authority import ed25519_public_from_seed, ed25519_sign


def _base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


class CleanInstallEd25519VerificationTest(unittest.TestCase):
    def test_valid_envelope_verifies_and_tampering_fails(self):
        seed = bytes.fromhex("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f")
        unsigned = {
            "authority_id": "authority:test:001",
            "action": "RUN_START",
            "subject_id": "world:test",
            "revision": 7,
        }
        public_key = ed25519_public_from_seed(seed)
        signature = ed25519_sign(seed, signing_message(unsigned))

        self.assertTrue(verify_ed25519(_base64url(public_key), _base64url(signature), unsigned))
        self.assertFalse(
            verify_ed25519(
                _base64url(public_key),
                _base64url(signature),
                {**unsigned, "revision": 8},
            )
        )
        altered_signature = signature[:-1] + bytes([signature[-1] ^ 1])
        self.assertFalse(verify_ed25519(_base64url(public_key), _base64url(altered_signature), unsigned))

    def test_malformed_base64url_fails_closed(self):
        self.assertFalse(verify_ed25519("not+a+base64url", "%%%", {"authority_id": "invalid"}))


if __name__ == "__main__":
    unittest.main()
