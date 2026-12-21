from __future__ import annotations

"""Shared deterministic pre-launch helpers.

Nothing in this module advances the HWS scheduler.  It only verifies, assembles,
hashes, classifies, samples precommitted Day-0 configuration values, and loads
the frozen HWS identity/checkpoint interfaces.
"""

import contextlib
import copy
import hashlib
import json
import math
import os
import stat
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Iterator


PACKAGE_VERSION = "1.0.2"
GENERATED_ON = "2026-08-14"
CAPABILITY_ARCHIVE = (
    "ELBA_WORLD_EUROPE_1890_CAPABILITY_PACK_DYNAMIC_CAMPAIGN_"
    "HARDENED_CANDIDATE_v1.3.1.zip"
)
CAPABILITY_SHA256 = "f0ac5c258612ae2cdbb14ef8febcd6e33649f7eb557250836ffe7aa9bdd0880d"
CAPABILITY_MANIFEST = (
    "EUROPE_1890_DYNAMIC_CAMPAIGN_HARDENED_CANDIDATE_MANIFEST_1.3.1.json"
)
CAPABILITY_MANIFEST_SHA256 = (
    "0e5770054558893585913baacc95b856d13420134197608095c1649df588ba77"
)
CAPABILITY_AUDIT_SHA256 = (
    "5b4120f76907e694afa2d2dfc3e6a71145bc7bcd7e63da4d1f4daf2389325a3a"
)
FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256 = (
    "114b8f2037a1194f2886c769df7efde7c890e14c2770341283a2a1b2b793055d"
)
ACCEPTANCE_SHA256 = "ecc430c3c19d86261f85e1f6210f3e38e45778e7075c8e91bd4230797da6c458"
AUTHORIZATION_SHA256 = (
    "d977eb204de5d177f7b58ed59029813f1d05852271f5398818259789df875a82"
)
GOVERNANCE_REVIEW_SHA256 = (
    "79517af5be99881a25afc16a209c29feb4f5d7a1f6fba1ea7f48edbedd03ce5e"
)
AUTHORITY_ADMISSION_AUTHORIZATION_SHA256 = (
    "f08b6cbea1f34bf0d492b930587eb7ee176af016c0d9c82ff6b494cb51ce4514"
)
TECHNICAL_FAILURE_002_REVIEW_SHA256 = (
    "a8de7f1434920e8cf3fae45629ce2a2d3eba7b7d6d06c95532e423a2c02ebeab"
)
HWS_SHA256 = "75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af"
SEED_MATERIAL = (
    "ELBA_WORLD|EUROPE1890|DAY0_ACTUAL_REALIZATION|v1|"
    f"{FROZEN_REALIZATION_SOURCE_CAPABILITY_SHA256}|{HWS_SHA256}|{ACCEPTANCE_SHA256}"
)
SEED_DIGEST = "209f9ad86f254624378d1f416394f26fe702f6e4a3bd86ac03c685b80f490620"
SEED_INTEGER = int(SEED_DIGEST, 16)
REALIZATION_SEMANTICS_VERSION = "EUROPE1890-DAY0-ACTUAL-REALIZATION-1"
PRELAUNCH_RNG_SCHEMA = "EUROPE1890-SEMANTIC-RNG-ADDRESS-1"
DAY0_TIME = "1890-12-31T23:59:59"
DAY1_BOUNDARY = "1891-01-01T00:00:00"


def package_root() -> Path:
    return Path(__file__).resolve().parents[2]


def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def verify_seed_authority() -> None:
    actual = hashlib.sha256(SEED_MATERIAL.encode("utf-8")).hexdigest()
    if actual != SEED_DIGEST:
        raise ValueError(f"authoritative seed material mismatch: {actual}")


def semantic_address(kind: str, *parts: str) -> dict[str, Any]:
    return {
        "schema": PRELAUNCH_RNG_SCHEMA,
        "realization_semantics_version": REALIZATION_SEMANTICS_VERSION,
        "top_level_seed_sha256": SEED_DIGEST,
        "kind": str(kind),
        "parts": [str(part) for part in parts],
    }


def semantic_uniform(kind: str, *parts: str) -> tuple[float, str, dict[str, Any]]:
    address = semantic_address(kind, *parts)
    digest = hashlib.sha256(canonical_json_bytes(address)).hexdigest()
    # Open interval (0,1), using all 256 digest bits; no truncation.
    uniform = (int(digest, 16) + 0.5) / float(1 << 256)
    return uniform, digest, address


def triangular_quantile(distribution: dict[str, Any], quantile: float) -> float:
    low = float(distribution["minimum"])
    mode = float(distribution["mode"])
    high = float(distribution["maximum"])
    if not (low <= mode <= high):
        raise ValueError(f"invalid triangular distribution: {distribution}")
    if high == low:
        return low
    q = max(0.0, min(1.0, float(quantile)))
    split = (mode - low) / (high - low)
    if q <= split and split > 0.0:
        return low + math.sqrt(q * (high - low) * (mode - low))
    if split >= 1.0:
        return high
    return high - math.sqrt((1.0 - q) * (high - low) * (high - mode))


def weighted_choice(
    options: list[dict[str, Any]], quantile: float
) -> tuple[str, list[dict[str, Any]]]:
    if not options:
        raise ValueError("weighted choice requires at least one option")
    total = sum(float(option["epistemic_weight"]) for option in options)
    if total <= 0:
        raise ValueError("weighted choice has non-positive total weight")
    cumulative = 0.0
    trace = []
    selected = str(options[-1]["form"])
    for option in options:
        weight = float(option["epistemic_weight"]) / total
        lower = cumulative
        cumulative += weight
        trace.append(
            {
                "form": str(option["form"]),
                "normalized_weight": weight,
                "interval": [lower, cumulative],
            }
        )
        if quantile < cumulative:
            selected = str(option["form"])
            break
    return selected, trace


def _safe_extract(archive: Path, destination: Path) -> list[dict[str, Any]]:
    destination.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    with zipfile.ZipFile(archive) as bundle:
        for info in bundle.infolist():
            name = info.filename
            path = PurePosixPath(name)
            mode = info.external_attr >> 16
            file_type = stat.S_IFMT(mode)
            if name in seen:
                raise ValueError(f"duplicate ZIP member: {name}")
            seen.add(name)
            if path.is_absolute() or ".." in path.parts or "\\" in name or "\x00" in name:
                raise ValueError(f"unsafe ZIP path: {name}")
            if file_type == stat.S_IFLNK:
                raise ValueError(f"ZIP symlink prohibited: {name}")
            if not info.is_dir() and file_type not in (0, stat.S_IFREG):
                raise ValueError(f"non-regular ZIP member: {name}")
            target = destination.joinpath(*path.parts)
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            data = bundle.read(info)
            target.write_bytes(data)
            rows.append(
                {
                    "path": name,
                    "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
            )
    return sorted(rows, key=lambda row: row["path"])


@contextlib.contextmanager
def extracted_baseline(root: Path | None = None) -> Iterator[dict[str, Path]]:
    root = root or package_root()
    baseline = root / "baseline"
    archive = baseline / CAPABILITY_ARCHIVE
    manifest_path = baseline / CAPABILITY_MANIFEST
    if file_sha256(archive) != CAPABILITY_SHA256:
        raise ValueError("campaign-qualified Capability Pack SHA-256 mismatch")
    if file_sha256(manifest_path) != CAPABILITY_MANIFEST_SHA256:
        raise ValueError("detached Capability Pack Manifest SHA-256 mismatch")
    manifest = load_json(manifest_path)
    expected = {row["path"]: row for row in manifest["files"]}
    if manifest.get("file_count") != 328 or len(expected) != 328:
        raise ValueError("campaign-qualified Manifest member count mismatch")
    with tempfile.TemporaryDirectory(prefix="europe1890-prelaunch-") as raw_temp:
        temp = Path(raw_temp)
        capability = temp / "capability_pack"
        actual_rows = _safe_extract(archive, capability)
        actual = {row["path"]: row for row in actual_rows}
        if set(actual) != set(expected):
            raise ValueError("Capability Pack path set differs from detached Manifest")
        mismatches = [
            path
            for path, row in expected.items()
            if actual[path]["bytes"] != row["bytes"]
            or actual[path]["sha256"] != row["sha256"]
        ]
        if mismatches:
            raise ValueError(
                "Capability Pack member mismatch: " + ", ".join(mismatches[:8])
            )
        hws_archive = capability / "hws/HWS_3.5.0_RELEASE.zip"
        if file_sha256(hws_archive) != HWS_SHA256:
            raise ValueError("frozen HWS 3.5.0 release SHA-256 mismatch")
        hws_extract = temp / "hws"
        _safe_extract(hws_archive, hws_extract)
        hws_root = hws_extract / "HWS_3.5.0_RELEASE"
        if not (hws_root / "hws32/identity.py").is_file():
            raise ValueError("HWS 3.5.0 executable source tree missing")
        yield {
            "temp": temp,
            "capability": capability,
            "hws": hws_root,
            "manifest": manifest_path,
        }


@contextlib.contextmanager
def imported_hws(paths: dict[str, Path]) -> Iterator[None]:
    additions = [str(paths["capability"]), str(paths["hws"])]
    old_path = list(sys.path)
    for addition in reversed(additions):
        if addition not in sys.path:
            sys.path.insert(0, addition)
    old_force = os.environ.get("EUROPE1890_FORCE_EMBEDDED_HWS")
    os.environ["EUROPE1890_FORCE_EMBEDDED_HWS"] = "1"
    try:
        yield
    finally:
        sys.path[:] = old_path
        if old_force is None:
            os.environ.pop("EUROPE1890_FORCE_EMBEDDED_HWS", None)
        else:
            os.environ["EUROPE1890_FORCE_EMBEDDED_HWS"] = old_force


def apply_campaign_overlay(capability: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    base_path = capability / "initialization/DAY0_HWS35_STATIC_STATE.json"
    overlay = load_json(
        capability
        / "initialization/DAY0_HWS35_DYNAMIC_QUALIFICATION_OVERLAY_v1.3.0.json"
    )
    if file_sha256(base_path) != overlay["base_state_sha256"]:
        raise ValueError("qualified campaign overlay base-state SHA-256 mismatch")
    state = load_json(base_path)
    for actor_id, patch in sorted(overlay["actor_patch"].items()):
        if actor_id not in state["actors"]:
            raise ValueError(f"campaign overlay actor patch target missing: {actor_id}")
        state["actors"][actor_id].update(copy.deepcopy(patch))
    for actor_id, actor in sorted(overlay["actor_additions"].items()):
        if actor_id in state["actors"]:
            raise ValueError(f"campaign overlay actor addition collides: {actor_id}")
        state["actors"][actor_id] = copy.deepcopy(actor)
    state["agency"] = copy.deepcopy(overlay["agency_replacement"])
    for country, regime_case in sorted(overlay["finance_country_regime_cases"].items()):
        state["structural"]["countries"][country]["finance"][
            "campaign_monetary_regime_case"
        ] = regime_case
    return state, overlay


def actual_federates():
    from adapters.europe1890_hws35_dynamic import build_europe1890_actual_federates

    return build_europe1890_actual_federates()


def adapter_descriptors(capability: Path) -> list[dict[str, str]]:
    source = capability / "adapters/europe1890_hws35_dynamic.py"
    overlay = (
        capability
        / "initialization/DAY0_HWS35_DYNAMIC_QUALIFICATION_OVERLAY_v1.3.0.json"
    )
    runtime_binding = (
        capability / "mappings/EUROPE1890_HWS35_COMPOSITE_RUNTIME_BINDING.json"
    )
    return [
        {
            "id": "EUROPE1890_AUTHORITY_ADMISSION_FINANCE_PERCEPTION_ADAPTER_SOURCE",
            "sha256": file_sha256(source),
        },
        {
            "id": "EUROPE1890_DYNAMIC_QUALIFICATION_OVERLAY_V1_3_0",
            "sha256": file_sha256(overlay),
        },
        {
            "id": "EUROPE1890_HWS35_COMPOSITE_RUNTIME_BINDING",
            "sha256": file_sha256(runtime_binding),
        },
    ]


def assert_day0_boundary(state: dict[str, Any]) -> None:
    runtime = state.get("runtime", {})
    anchor = state.get("canonical_anchor", {})
    if state.get("time") != DAY0_TIME:
        raise ValueError("actual realization is not at the frozen Day-0 time")
    if runtime.get("month_index") != 0 or runtime.get("event_sequence") != 0:
        raise ValueError("actual realization has advanced scheduler/event counters")
    if anchor.get("authority_state", {}).get("simulation_1891_plus") != "NOT_STARTED":
        raise ValueError("actual realization reports 1891+ simulation started")
    if anchor.get("authority_state", {}).get("canonical_freeze") != "DISABLED":
        raise ValueError("Canonical Freeze is not disabled")
