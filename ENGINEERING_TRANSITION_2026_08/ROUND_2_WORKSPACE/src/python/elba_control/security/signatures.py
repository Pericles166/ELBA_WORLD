from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping

from elba_world_runtime.authority import (
    SignatureEnvelope,
    TrustPolicy,
    ed25519_verify,
    verify_authority_envelope,
)
from elba_world_runtime.canonical_json import authority_signing_message, canonical_sha256
from elba_world_runtime.identity import TypedRef

from ..protocol.errors import ControlError, ErrorDescriptor
from ..protocol.messages import CommandEnvelope

SIGNATURE_PROFILE = "ED25519/JCS-SHA256/v1"


def trust_policy_sha256(policy: TrustPolicy) -> str:
    return canonical_sha256(
        {
            "policy_id": policy.policy_id,
            "revision_id": policy.revision_id,
            "root_key_ids": sorted(policy.root_key_ids),
            "keys": {
                key_id: {
                    "public_key_hex": key.public_key.hex(),
                    "subject": key.subject,
                    "roles": sorted(key.roles),
                    "valid_from": key.valid_from,
                    "valid_until": key.valid_until,
                    "revoked_intervals": key.revoked_intervals,
                    "delegated_by_key_id": key.delegated_by_key_id,
                    "permitted_subject_prefixes": key.permitted_subject_prefixes,
                    "permitted_actions": sorted(key.permitted_actions),
                }
                for key_id, key in sorted(policy.keys.items())
            },
        }
    )


def signing_message(unsigned_envelope: Mapping[str, Any]) -> bytes:
    """Return the single V3 authority signing representation.

    Control-plane verification deliberately delegates canonicalization and
    domain separation to the world-runtime authority primitive.  Keeping one
    implementation prevents a command envelope from acquiring a different
    signature meaning at the GUI/control boundary.
    """
    return authority_signing_message(unsigned_envelope)


def verify_ed25519(public_key_base64url: str, signature_base64url: str, unsigned_envelope: Mapping[str, Any]) -> bool:
    """Verify an Ed25519/JCS-SHA256 authority message using stdlib V3 crypto.

    Base64url decoding is strict and every malformed/canonicalization failure
    fails closed.  No optional package is required in a clean locked install.
    """
    try:
        key = base64.b64decode(
            public_key_base64url + "=" * (-len(public_key_base64url) % 4),
            altchars=b"-_",
            validate=True,
        )
        signature = base64.b64decode(
            signature_base64url + "=" * (-len(signature_base64url) % 4),
            altchars=b"-_",
            validate=True,
        )
        return ed25519_verify(key, signing_message(unsigned_envelope), signature)
    except (ValueError, TypeError, UnicodeEncodeError):
        return False


@dataclass(frozen=True, slots=True)
class VerifiedAuthority:
    authority_id: str
    governed_subject: str
    action: str
    payload_sha256: str
    envelope_sha256: str
    key_id: str
    signed_at: str


class AuthorityEnvelopeVerifier:
    """Verify one exact payload against immutable shared-runtime authority.

    Client-supplied booleans are deliberately ignored.  Signature meaning,
    delegation, key subject/action scope and revocation are evaluated by the
    shared V3 verifier; this wrapper adds current authority status/lifetime and
    exact payload binding for control gateways.
    """

    def __init__(self, trust_policy: TrustPolicy, *, clock=lambda: datetime.now(timezone.utc)) -> None:
        self.trust_policy = trust_policy
        self.clock = clock

    @staticmethod
    def _typed_ref(value: Mapping[str, Any]) -> TypedRef:
        return TypedRef(
            ref_type=str(value["ref_type"]),
            object_id=value.get("object_id"),
            revision_id=value.get("revision_id"),
            sha256=str(value["sha256"]),
            schema_sha256=value.get("schema_sha256"),
            artifact_path_hint=value.get("artifact_path_hint"),
            valid_time=value.get("valid_time"),
            selector=value.get("selector"),
        )

    def verify(
        self,
        envelope: Mapping[str, Any] | None,
        payload: Mapping[str, Any],
        *,
        subject_type: str,
        required_action: str,
    ) -> VerifiedAuthority:
        if not isinstance(envelope, Mapping):
            raise ControlError(ErrorDescriptor("EW-AUTH-403-NO_EFFECTIVE_AUTHORITY", "AUTHORITY_MISSING", "A signed authority envelope is required."))
        signature_value = envelope.get("signature")
        subject_ref = envelope.get("subject_ref")
        scope = envelope.get("scope")
        if not isinstance(signature_value, Mapping) or not isinstance(subject_ref, Mapping) or not isinstance(scope, Mapping):
            raise ControlError(ErrorDescriptor("EW-TRUST-422-SIGNATURE_INVALID", "SIGNATURE_INVALID", "Authority envelope structure is invalid."))
        payload_sha256 = canonical_sha256(payload)
        governed_subject = str(subject_ref.get("object_id") or "")
        if (
            envelope.get("payload_sha256") != payload_sha256
            or envelope.get("action") != required_action
            or envelope.get("status") != "ACTIVE"
            or scope.get("subject_type") != subject_type
            or scope.get("payload_sha256") != payload_sha256
            or not governed_subject
        ):
            raise ControlError(ErrorDescriptor("EW-HASH-422-CONTENT_MISMATCH", "HASH_MISMATCH", "Authority envelope does not bind the exact payload, action, status and subject type."))
        try:
            signature = SignatureEnvelope(
                profile=str(signature_value["profile"]),
                key_id=str(signature_value["key_id"]),
                signer_subject=str(signature_value["signer_subject"]),
                signature_base64url=str(signature_value["signature_base64url"]),
                signed_at=str(signature_value["signed_at"]),
                trust_policy_ref=self._typed_ref(signature_value["trust_policy_ref"]),
            )
            unsigned = {key: value for key, value in envelope.items() if key != "signature"}
            valid_from = datetime.fromisoformat(str(envelope["valid_from"]).replace("Z", "+00:00"))
            valid_until_value = envelope.get("valid_until")
            valid_until = datetime.fromisoformat(str(valid_until_value).replace("Z", "+00:00")) if valid_until_value else None
        except (KeyError, TypeError, ValueError) as exc:
            raise ControlError(ErrorDescriptor("EW-TRUST-422-SIGNATURE_INVALID", "SIGNATURE_INVALID", "Authority envelope fields are invalid.")) from exc
        now = self.clock()
        if now.tzinfo is None or now < valid_from or (valid_until is not None and now >= valid_until):
            raise ControlError(ErrorDescriptor("EW-AUTH-403-AUTHORITY_EXPIRED", "AUTHORITY_EXPIRED", "Authority is not currently effective."))
        key = self.trust_policy.keys.get(signature.key_id)
        if (
            signature.trust_policy_ref.sha256 != trust_policy_sha256(self.trust_policy)
            or key is None
            or not key.valid_at(now.isoformat())
        ):
            raise ControlError(ErrorDescriptor("EW-TRUST-403-SIGNER_UNTRUSTED", "SIGNER_UNTRUSTED", "Signing key is unknown, expired or revoked."))
        if not verify_authority_envelope(
            unsigned,
            signature,
            self.trust_policy,
            governed_subject=governed_subject,
            action=required_action,
        ):
            raise ControlError(ErrorDescriptor("EW-TRUST-422-SIGNATURE_INVALID", "SIGNATURE_INVALID", "Authority signature, signer subject or delegated scope is invalid."))
        return VerifiedAuthority(
            authority_id=str(envelope.get("authority_id") or ""),
            governed_subject=governed_subject,
            action=required_action,
            payload_sha256=payload_sha256,
            envelope_sha256=canonical_sha256(envelope),
            key_id=signature.key_id,
            signed_at=signature.signed_at,
        )


@dataclass(frozen=True, slots=True)
class VerifiedCommandSignature:
    key_id: str
    principal_id: str
    requested_action: str
    signature_sha256: str
    trust_policy_id: str
    trust_policy_revision: str


class CommandSignatureVerifier:
    """Verify the detached signature over the exact canonical command.

    The signer, principal, requested capability and trust-policy revision are
    all bound independently of the GUI role label.  A caller-supplied
    ``signature_valid`` flag is never accepted.
    """

    def __init__(self, trust_policy: TrustPolicy) -> None:
        self.trust_policy = trust_policy

    def verify(self, envelope: CommandEnvelope) -> VerifiedCommandSignature:
        principal_id = str(envelope.principal_ref.get("object_id") or "")
        signature_value = envelope.signature
        try:
            signature = SignatureEnvelope(
                profile=str(signature_value["profile"]),
                key_id=str(signature_value["key_id"]),
                signer_subject=str(signature_value["signer_subject"]),
                signature_base64url=str(signature_value["signature_base64url"]),
                signed_at=str(signature_value["signed_at"]),
                trust_policy_ref=AuthorityEnvelopeVerifier._typed_ref(signature_value["trust_policy_ref"]),
            )
            requested_at = datetime.fromisoformat(envelope.requested_at.replace("Z", "+00:00"))
            signed_at = datetime.fromisoformat(signature.signed_at.replace("Z", "+00:00"))
        except (KeyError, TypeError, ValueError) as exc:
            raise ControlError(ErrorDescriptor("EW-TRUST-422-SIGNATURE_INVALID", "SIGNATURE_INVALID", "Command signature fields are invalid.")) from exc
        key = self.trust_policy.keys.get(signature.key_id)
        if (
            not principal_id
            or signature.signer_subject != principal_id
            or signed_at > requested_at
            or key is None
            or signature.trust_policy_ref.sha256 != trust_policy_sha256(self.trust_policy)
            or not key.valid_at(envelope.requested_at)
            or not self.trust_policy.validate_delegation(key, principal_id, envelope.requested_action, envelope.requested_at)
            or not verify_authority_envelope(
                envelope.unsigned_document,
                signature,
                self.trust_policy,
                governed_subject=principal_id,
                action=envelope.requested_action,
            )
        ):
            raise ControlError(ErrorDescriptor("EW-TRUST-422-SIGNATURE_INVALID", "SIGNATURE_INVALID", "Command signature, principal, capability or trust binding is invalid."))
        return VerifiedCommandSignature(
            key_id=signature.key_id,
            principal_id=principal_id,
            requested_action=envelope.requested_action,
            signature_sha256=canonical_sha256(signature_value),
            trust_policy_id=self.trust_policy.policy_id,
            trust_policy_revision=self.trust_policy.revision_id,
        )
