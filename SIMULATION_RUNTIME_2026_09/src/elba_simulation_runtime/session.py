"""Workspace-local run status, control, journal, and artifact storage."""

from __future__ import annotations

import json
import os
import re
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Mapping


_SAFE_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_PROTECTED_WORKSPACE_CHILDREN = frozenset({".git", ".agents", ".codex"})


def runtime_workspace_root() -> Path:
    configured = os.environ.get("ELBA_SIMULATION_WORKSPACE")
    if configured:
        root = Path(configured).expanduser().resolve()
        if not root.is_dir():
            raise ValueError(f"ELBA_SIMULATION_WORKSPACE does not exist: {root}")
        if not (root / "SIMULATION_RUNTIME_DISCOVERY_REPORT.md").is_file() or not (
            root / "pyproject.toml"
        ).is_file():
            raise ValueError(
                "ELBA_SIMULATION_WORKSPACE must identify the simulation runtime repository"
            )
        return root
    candidates = (Path.cwd(), *Path.cwd().parents, *Path(__file__).resolve().parents)
    for candidate in candidates:
        if (candidate / "SIMULATION_RUNTIME_DISCOVERY_REPORT.md").is_file() and (
            candidate / "pyproject.toml"
        ).is_file():
            return candidate.resolve()
    mission_root = Path(r"D:\ELBA_WORLD\SIMULATION_RUNTIME_2026_09")
    if mission_root.is_dir():
        return mission_root.resolve()
    raise ValueError(
        "cannot locate the simulation runtime workspace; set ELBA_SIMULATION_WORKSPACE"
    )


def validate_run_id(run_id: str) -> str:
    if _SAFE_RUN_ID.fullmatch(run_id) is None:
        raise ValueError("run ID must use 1-128 letters, digits, dot, underscore, or hyphen")
    return run_id


class SessionStore:
    def __init__(self, runtime_root: str | Path, run_id: str) -> None:
        workspace_root = runtime_workspace_root()
        self.workspace_root = workspace_root
        self.runtime_root = Path(runtime_root).expanduser().resolve()
        if self.runtime_root != workspace_root and workspace_root not in self.runtime_root.parents:
            raise ValueError(
                f"runtime data must remain inside the simulation workspace: {workspace_root}"
            )
        relative_parts = self.runtime_root.relative_to(workspace_root).parts
        if relative_parts and relative_parts[0].casefold() in _PROTECTED_WORKSPACE_CHILDREN:
            raise ValueError("runtime data cannot target protected workspace metadata")
        self.run_id = validate_run_id(run_id)
        self.runs_root = self.runtime_root / "runs"
        self.run_root = self.runs_root / self.run_id
        if self.runs_root not in self.run_root.parents:
            raise ValueError("run path escapes runtime root")
        self.status_path = self.run_root / "status.json"
        self.control_path = self.run_root / "control.json"
        self.events_path = self.run_root / "events.jsonl"
        self.rng_trace_path = self.run_root / "rng-trace.jsonl"
        self.evolution_path = self.run_root / "evolution.jsonl"
        self.result_path = self.run_root / "simulation-result.json"
        self.world_trace_path = self.run_root / "world-trace.json"
        self.observation_package_path = self.run_root / "observation-package.json"
        self.writing_root = self.run_root / "writing"
        self.lock_path = self.run_root / ".execution.lock"
        self._execution_lease_held = False
        self._assert_storage_path(self.run_root)

    @property
    def execution_lease_held(self) -> bool:
        return self._execution_lease_held

    def _assert_storage_path(self, path: Path) -> Path:
        """Resolve existing junctions/symlinks and enforce both storage roots."""

        resolved = path.resolve()
        if (
            resolved != self.workspace_root
            and self.workspace_root not in resolved.parents
        ):
            raise ValueError("runtime storage path escapes the simulation workspace")
        if (
            resolved != self.runtime_root
            and self.runtime_root not in resolved.parents
        ):
            raise ValueError("runtime storage path escapes the selected runtime root")
        relative_parts = resolved.relative_to(self.workspace_root).parts
        if relative_parts and relative_parts[0].casefold() in _PROTECTED_WORKSPACE_CHILDREN:
            raise ValueError("runtime storage path targets protected workspace metadata")
        return resolved

    def create(self) -> None:
        self._assert_storage_path(self.run_root)
        if self.run_root.exists():
            raise FileExistsError(
                f"run {self.run_id!r} already exists; use resume or choose another --run-id"
            )
        self.run_root.mkdir(parents=True)
        self._assert_storage_path(self.run_root)
        self.write_control("NONE")

    def require_existing(self) -> None:
        self._assert_storage_path(self.run_root)
        if not self.run_root.is_dir() or not self.status_path.is_file():
            raise FileNotFoundError(f"run {self.run_id!r} does not exist")

    def _atomic_json(self, path: Path, value: Mapping[str, Any]) -> None:
        self._assert_storage_path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._assert_storage_path(path.parent)
        temporary = path.with_name(
            f".{path.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp"
        )
        encoded = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        with temporary.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(encoded)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)

    def _read_json(self, path: Path) -> dict[str, Any]:
        self._assert_storage_path(path)
        with path.open("r", encoding="utf-8") as stream:
            value = json.load(
                stream,
                object_pairs_hook=self._without_duplicate_keys,
                parse_constant=self._reject_constant,
            )
        if not isinstance(value, dict):
            raise ValueError(f"expected JSON object in {path}")
        return value

    @staticmethod
    def _without_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        value: dict[str, Any] = {}
        for key, item in pairs:
            if key in value:
                raise ValueError(f"duplicate JSON key: {key!r}")
            value[key] = item
        return value

    @staticmethod
    def _reject_constant(value: str) -> None:
        raise ValueError(f"non-finite JSON number is not permitted: {value}")

    def write_status(self, status: Mapping[str, Any]) -> None:
        self._atomic_json(self.status_path, status)

    def read_status(self) -> dict[str, Any]:
        self.require_existing()
        return self._read_json(self.status_path)

    def write_control(self, request: str, **fields: Any) -> None:
        self._atomic_json(
            self.control_path,
            {"schema_version": "ELBA-SR0-CONTROL/1", "request": request, **fields},
        )

    def read_control(self) -> dict[str, Any]:
        if not self.control_path.is_file():
            return {"schema_version": "ELBA-SR0-CONTROL/1", "request": "NONE"}
        return self._read_json(self.control_path)

    def _append_jsonl(
        self, path: Path, records: tuple[Mapping[str, object], ...]
    ) -> None:
        if not records:
            return
        self._assert_storage_path(path)
        with path.open("a", encoding="utf-8", newline="\n") as stream:
            for record in records:
                stream.write(
                    json.dumps(
                        record,
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                        allow_nan=False,
                    )
                )
                stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())

    def append_events(self, events: tuple[dict[str, object], ...]) -> None:
        if not self.execution_lease_held:
            raise RuntimeError("event append requires the session execution lease")
        self._append_jsonl(self.events_path, events)

    def append_rng_trace(self, record: Mapping[str, object]) -> None:
        if not self.execution_lease_held:
            raise RuntimeError("RNG trace append requires the session execution lease")
        self._append_jsonl(self.rng_trace_path, (record,))

    def append_evolution(self, record: Mapping[str, object]) -> None:
        if not self.execution_lease_held:
            raise RuntimeError("evolution append requires the session execution lease")
        self._append_jsonl(self.evolution_path, (record,))

    def write_result(self, result: Mapping[str, Any]) -> None:
        if not self.execution_lease_held:
            raise RuntimeError("result publication requires the session execution lease")
        self._atomic_json(self.result_path, result)

    def write_world_trace(self, bundle: Mapping[str, Any]) -> None:
        if not self.execution_lease_held:
            raise RuntimeError("world-trace publication requires the session execution lease")
        self._atomic_json(self.world_trace_path, bundle)

    def write_observation_package(self, package: Mapping[str, Any]) -> None:
        if not self.execution_lease_held:
            raise RuntimeError("observation publication requires the session execution lease")
        self._atomic_json(self.observation_package_path, package)

    def read_observation_package(self) -> dict[str, Any]:
        self.require_existing()
        if not self.observation_package_path.is_file():
            raise FileNotFoundError(
                f"run {self.run_id!r} has no committed observation package"
            )
        return self._read_json(self.observation_package_path)

    def write_draft(self, kind: str, artifact: Mapping[str, Any]) -> Path:
        if not self.execution_lease_held:
            raise RuntimeError("writing publication requires the session execution lease")
        filenames = {
            "DAILY_LOG": "daily-log.json",
            "ANNUAL_CHRONICLE": "annual-chronicle.json",
            "HISTORICAL_ANALYSIS": "historical-analysis.json",
        }
        try:
            filename = filenames[kind]
        except KeyError as error:
            raise ValueError(f"unsupported writing artifact kind: {kind!r}") from error
        path = self.writing_root / filename
        self._atomic_json(path, artifact)
        return path

    @contextmanager
    def execution_lock(self):
        """Hold the single-writer lock for a simulation process."""

        self._assert_storage_path(self.lock_path)
        with self.lock_path.open("a+b") as handle:
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"\0")
                handle.flush()
                os.fsync(handle.fileno())
            handle.seek(0)
            try:
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as error:
                raise RuntimeError(
                    f"run {self.run_id!r} already has an active simulation process"
                ) from error
            try:
                self._execution_lease_held = True
                yield
            finally:
                self._execution_lease_held = False
                handle.seek(0)
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
