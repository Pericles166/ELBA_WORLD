"""Pure-stdlib Ed25519/JCS verification and explicit authority graph reduction."""

from __future__ import annotations

import base64
import hashlib
from dataclasses import dataclass
from datetime import datetime
from types import MappingProxyType
from typing import Iterable, Mapping

from .canonical_json import authority_signing_message
from .identity import TypedRef, system_instant

# RFC 8032 Edwards25519 parameters.
_Q = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _Q - 2, _Q)) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(_D * y * y + 1, _Q - 2, _Q) % _Q
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q:
        x = x * _I % _Q
    if (x * x - xx) % _Q:
        raise ValueError("invalid Edwards point")
    return x


_BY = 4 * pow(5, _Q - 2, _Q) % _Q
_BX = _xrecover(_BY)
if _BX & 1:
    _BX = _Q - _BX
_B = (_BX, _BY, 1, _BX * _BY % _Q)
_IDENTITY = (0, 1, 1, 0)


def _add(p, q):
    x1, y1, z1, t1 = p; x2, y2, z2, t2 = q
    a = (y1 - x1) * (y2 - x2) % _Q
    b = (y1 + x1) * (y2 + x2) % _Q
    c = 2 * _D * t1 * t2 % _Q
    d = 2 * z1 * z2 % _Q
    e = b - a; f = d - c; g = d + c; h = b + a
    return (e * f % _Q, g * h % _Q, f * g % _Q, e * h % _Q)


def _scalarmult(point, scalar: int):
    result = _IDENTITY; addend = point
    while scalar:
        if scalar & 1:
            result = _add(result, addend)
        addend = _add(addend, addend); scalar >>= 1
    return result


def _encodepoint(point) -> bytes:
    x, y, z, _ = point; zi = pow(z, _Q - 2, _Q); x = x * zi % _Q; y = y * zi % _Q
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decodepoint(encoded: bytes):
    if len(encoded) != 32:
        raise ValueError("encoded point must be 32 bytes")
    value = int.from_bytes(encoded, "little"); y = value & ((1 << 255) - 1); sign = value >> 255
    if y >= _Q:
        raise ValueError("non-canonical point")
    x = _xrecover(y)
    if (x & 1) != sign:
        x = _Q - x
    point = (x, y, 1, x * y % _Q)
    if _encodepoint(point) != encoded:
        raise ValueError("non-canonical point encoding")
    if (
        _encodepoint(_scalarmult(point, _L)) != _encodepoint(_IDENTITY)
        or _encodepoint(_scalarmult(point, 8)) == _encodepoint(_IDENTITY)
    ):
        raise ValueError("point is outside the prime-order subgroup")
    return point


def ed25519_verify(public_key: bytes, message: bytes, signature: bytes) -> bool:
    try:
        if len(public_key) != 32 or len(signature) != 64:
            return False
        encoded_r, encoded_s = signature[:32], signature[32:]
        scalar_s = int.from_bytes(encoded_s, "little")
        if scalar_s >= _L:
            return False
        point_a = _decodepoint(public_key); point_r = _decodepoint(encoded_r)
        challenge = int.from_bytes(hashlib.sha512(encoded_r + public_key + message).digest(), "little") % _L
        return _encodepoint(_scalarmult(_B, scalar_s)) == _encodepoint(_add(point_r, _scalarmult(point_a, challenge)))
    except (ValueError, OverflowError):
        return False


def ed25519_public_from_seed(seed: bytes) -> bytes:
    if len(seed) != 32: raise ValueError("Ed25519 seed must be 32 bytes")
    digest = hashlib.sha512(seed).digest(); scalar = int.from_bytes(bytes([digest[0] & 248]) + digest[1:31] + bytes([(digest[31] & 63) | 64]), "little")
    return _encodepoint(_scalarmult(_B, scalar))


def ed25519_sign(seed: bytes, message: bytes) -> bytes:
    """Deterministic RFC 8032 signing, used for fixtures and local candidate records."""
    if len(seed) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes")
    digest = hashlib.sha512(seed).digest(); scalar_bytes = bytes([digest[0] & 248]) + digest[1:31] + bytes([(digest[31] & 63) | 64]); scalar = int.from_bytes(scalar_bytes, "little")
    public = _encodepoint(_scalarmult(_B, scalar)); nonce = int.from_bytes(hashlib.sha512(digest[32:] + message).digest(), "little") % _L
    encoded_r = _encodepoint(_scalarmult(_B, nonce)); challenge = int.from_bytes(hashlib.sha512(encoded_r + public + message).digest(), "little") % _L
    return encoded_r + int.to_bytes((nonce + challenge * scalar) % _L, 32, "little")


@dataclass(frozen=True)
class TrustKey:
    key_id: str
    public_key: bytes
    subject: str
    roles: frozenset[str]
    valid_from: str
    valid_until: str | None
    revoked_intervals: tuple[tuple[str, str | None], ...] = ()
    delegated_by_key_id: str | None = None
    permitted_subject_prefixes: tuple[str, ...] = ()
    permitted_actions: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if len(self.public_key) != 32:
            raise ValueError("Ed25519 trust key must be 32 bytes")
        system_instant(self.valid_from)
        if self.valid_until is not None:
            system_instant(self.valid_until)
        for left, right in self.revoked_intervals:
            system_instant(left)
            if right is not None:
                system_instant(right)

    def valid_at(self, when: str) -> bool:
        at = datetime.fromisoformat(system_instant(when).replace("Z", "+00:00")); start = datetime.fromisoformat(system_instant(self.valid_from).replace("Z", "+00:00"))
        if at < start: return False
        if self.valid_until and at >= datetime.fromisoformat(system_instant(self.valid_until).replace("Z", "+00:00")): return False
        for left, right in self.revoked_intervals:
            if at >= datetime.fromisoformat(system_instant(left).replace("Z", "+00:00")) and (right is None or at < datetime.fromisoformat(system_instant(right).replace("Z", "+00:00"))): return False
        return True


@dataclass(frozen=True)
class TrustPolicy:
    policy_id: str
    revision_id: str
    keys: Mapping[str, TrustKey]
    root_key_ids: frozenset[str]

    def __post_init__(self) -> None:
        keys = dict(self.keys)
        if any(key_id != key.key_id for key_id, key in keys.items()):
            raise ValueError("trust-policy key map identity mismatch")
        if not self.root_key_ids or not self.root_key_ids <= keys.keys():
            raise ValueError("trust-policy roots must resolve")
        if any(keys[root].delegated_by_key_id is not None for root in self.root_key_ids):
            raise ValueError("trust-policy root cannot itself be delegated")
        object.__setattr__(self, "keys", MappingProxyType(keys))

    def validate_delegation(self, key: TrustKey, subject: str, action: str, at: str) -> bool:
        if not key.valid_at(at): return False
        if key.permitted_subject_prefixes and not any(subject.startswith(prefix) for prefix in key.permitted_subject_prefixes): return False
        if key.permitted_actions and action not in key.permitted_actions: return False
        seen = set(); current = key
        while current.delegated_by_key_id is not None:
            if current.key_id in seen: return False
            seen.add(current.key_id); parent = self.keys.get(current.delegated_by_key_id)
            if parent is None or not parent.valid_at(at) or "DELEGATE" not in parent.roles: return False
            if parent.permitted_subject_prefixes and not any(subject.startswith(prefix) for prefix in parent.permitted_subject_prefixes): return False
            if parent.permitted_actions and action not in parent.permitted_actions: return False
            current = parent
        return current.key_id in self.root_key_ids


@dataclass(frozen=True)
class SignatureEnvelope:
    profile: str
    key_id: str
    signer_subject: str
    signature_base64url: str
    signed_at: str
    trust_policy_ref: TypedRef

    def __post_init__(self) -> None:
        system_instant(self.signed_at)


def verify_authority_envelope(unsigned_envelope: Mapping[str, object], signature: SignatureEnvelope, trust_policy: TrustPolicy, *, governed_subject: str, action: str) -> bool:
    if signature.profile != "ED25519/JCS-SHA256/v1": return False
    if signature.trust_policy_ref.object_id != trust_policy.policy_id or signature.trust_policy_ref.revision_id != trust_policy.revision_id:
        return False
    if "subject_id" in unsigned_envelope and unsigned_envelope["subject_id"] != governed_subject:
        return False
    if "action" in unsigned_envelope and unsigned_envelope["action"] != action:
        return False
    key = trust_policy.keys.get(signature.key_id)
    if key is None or key.subject != signature.signer_subject: return False
    if not trust_policy.validate_delegation(key, governed_subject, action, signature.signed_at): return False
    try:
        encoded = signature.signature_base64url + "=" * (-len(signature.signature_base64url) % 4)
        raw = base64.b64decode(encoded, altchars=b"-_", validate=True)
    except Exception:
        return False
    return ed25519_verify(key.public_key, authority_signing_message(unsigned_envelope), raw)


@dataclass(frozen=True)
class AuthorityGrant:
    authority_id: str
    subject_id: str
    revision_id: str
    action: str
    status: str
    valid_from: str
    valid_until: str | None
    supersedes_ids: tuple[str, ...]
    evidence_refs: tuple[TypedRef, ...]
    signature_valid: bool
    scope: frozenset[str] = frozenset()
    transaction_time: str | None = None


@dataclass(frozen=True)
class AuthorityDecision:
    status: str
    subject_id: str
    action: str
    evidence_path: tuple[str, ...]
    reasons: tuple[str, ...]


class AuthorityResolver:
    TERMINAL = {"REVOKED", "SUSPENDED", "INACTIVE"}

    def resolve(self, grants: Iterable[AuthorityGrant], subject_id: str, action: str, at_time: str, *, required_scope: str | None = None, external_authority_complete: bool = False) -> AuthorityDecision:
        all_grants = tuple(grants)
        if len({grant.authority_id for grant in all_grants}) != len(all_grants):
            return AuthorityDecision("CONFLICT", subject_id, action, tuple(sorted(grant.authority_id for grant in all_grants)), ("duplicate authority identity",))
        as_of = datetime.fromisoformat(system_instant(at_time).replace("Z", "+00:00"))
        relevant = [
            grant
            for grant in all_grants
            if grant.subject_id == subject_id
            and grant.action == action
            and (required_scope is None or required_scope in grant.scope)
            and (
                grant.transaction_time is None
                or datetime.fromisoformat(system_instant(grant.transaction_time).replace("Z", "+00:00")) <= as_of
            )
        ]
        if not relevant:
            status = "INACTIVE" if external_authority_complete else "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED"
            return AuthorityDecision(status, subject_id, action, (), ("no locally resolvable authority path",))
        if any(not grant.signature_valid for grant in relevant):
            return AuthorityDecision("INCOMPLETE", subject_id, action, tuple(g.authority_id for g in relevant), ("signature or trust validation failed",))
        successors: dict[str, list[str]] = {g.authority_id: [] for g in relevant}
        by_id = {g.authority_id: g for g in relevant}
        for grant in relevant:
            for predecessor in grant.supersedes_ids:
                if predecessor not in successors:
                    return AuthorityDecision("INCOMPLETE", subject_id, action, tuple(sorted(by_id)), ("supersession predecessor is not locally resolvable",))
                successors[predecessor].append(grant.authority_id)
        visiting: set[str] = set(); complete: set[str] = set()
        def visit(authority_id: str) -> bool:
            if authority_id in visiting: return False
            if authority_id in complete: return True
            visiting.add(authority_id)
            for successor in successors[authority_id]:
                if not visit(successor): return False
            visiting.remove(authority_id); complete.add(authority_id); return True
        if any(not visit(authority_id) for authority_id in sorted(by_id)):
            return AuthorityDecision("CONFLICT", subject_id, action, tuple(sorted(by_id)), ("authority supersession cycle",))
        if any(len(items) > 1 for items in successors.values()):
            return AuthorityDecision("CONFLICT", subject_id, action, tuple(sorted(by_id)), ("ambiguous supersession",))
        terminal = [g for g in relevant if not successors[g.authority_id]]
        if len(terminal) != 1:
            return AuthorityDecision("CONFLICT", subject_id, action, tuple(sorted(by_id)), ("multiple terminal declarations",))
        grant = terminal[0]; now = as_of; left = datetime.fromisoformat(system_instant(grant.valid_from).replace("Z", "+00:00"))
        right = datetime.fromisoformat(system_instant(grant.valid_until).replace("Z", "+00:00")) if grant.valid_until else None
        if now < left or (right and now >= right): status = "INACTIVE"
        elif grant.status in self.TERMINAL: status = "REVOKED" if grant.status == "REVOKED" else "INACTIVE"
        elif grant.status in {"ACTIVE", "APPROVED", "AUTHORIZED"}: status = "EFFECTIVE"
        else: status = "INCOMPLETE"
        path = []; current = grant
        while True:
            path.append(current.authority_id)
            if not current.supersedes_ids: break
            predecessor = next((by_id[x] for x in current.supersedes_ids if x in by_id), None)
            if predecessor is None: break
            current = predecessor
        return AuthorityDecision(status, subject_id, action, tuple(path), ())
