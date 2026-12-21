from __future__ import annotations

import importlib.resources
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import ConfigError
from .util import load_json, resolve_under


@dataclass(frozen=True)
class ProjectConfig:
    root: Path
    document: dict[str, Any]

    @property
    def project(self) -> str:
        return str(self.document["project"])

    @property
    def execution_profile(self) -> dict[str, Any]:
        return dict(self.document["execution_profile"])

    @property
    def governance(self) -> dict[str, Any]:
        return dict(self.document["governance"])

    def path(self, key: str) -> Path:
        try:
            relative = self.document["paths"][key]
        except KeyError as exc:
            raise ConfigError(f"unknown configured path: {key}") from exc
        return resolve_under(self.root, relative)

    def expected_hash(self, key: str) -> str:
        try:
            return str(self.document["hashes"][key]).lower()
        except KeyError as exc:
            raise ConfigError(f"unknown configured hash: {key}") from exc


def _default_document() -> dict[str, Any]:
    resource = importlib.resources.files("hwsctl.defaults").joinpath("europe1890.json")
    return __import__("json").loads(resource.read_text(encoding="utf-8"))


def load_project_config(root: Path, config_path: Path | None = None) -> ProjectConfig:
    root = root.resolve()
    if config_path is None:
        override = root / "config" / "hwsctl" / "europe1890.json"
        document = load_json(override) if override.is_file() else _default_document()
    else:
        document = load_json(config_path.resolve())

    if document.get("schema") != "HWSCTL-PROJECT-CONFIG-1":
        raise ConfigError("unsupported hwsctl project configuration schema")
    if document.get("project") != "ELBA_WORLD_EUROPE_1890":
        raise ConfigError("configuration is not for ELBA_WORLD_EUROPE_1890")
    return ProjectConfig(root=root, document=document)
