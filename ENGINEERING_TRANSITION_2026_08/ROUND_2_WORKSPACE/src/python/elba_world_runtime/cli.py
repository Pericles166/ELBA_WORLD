"""Nonofficial inspection/validation CLI for the V3 runtime package.

There is intentionally no execution, activation, official-run, Canon, or
qualification command in this entry point.
"""

from __future__ import annotations

import argparse
import json
from importlib.resources import files

from . import __version__
from .canonical_json import canonical_sha256
from .coverage import (
    REQUIRED_DOMAINS,
    REQUIRED_GLOBAL_IDENTITIES,
    coverage_manifest_from_mapping,
    validate_global_coverage,
)


def _resource_root():
    return files("elba_world_runtime").joinpath("resources", "global_world_v1")


def validate_resources() -> dict[str, object]:
    root = _resource_root()
    registry = json.loads(root.joinpath("entity_registry.json").read_text(encoding="utf-8"))
    entity_records = registry["entities"]
    identities = {item["id"] for item in entity_records}
    if len(identities) != len(entity_records):
        raise ValueError("global entity registry contains duplicate identities")
    coverage_files = tuple(
        sorted(
            (item for item in root.joinpath("coverage").iterdir() if item.name.endswith(".json")),
            key=lambda item: item.name,
        )
    )
    domain_files = {item.name.removesuffix(".json") for item in coverage_files}
    missing_domains = sorted(REQUIRED_DOMAINS - domain_files)
    missing_identities = sorted(REQUIRED_GLOBAL_IDENTITIES - identities)
    if missing_domains or missing_identities:
        raise ValueError({"missing_domains":missing_domains,"missing_identities":missing_identities})
    manifests = tuple(
        coverage_manifest_from_mapping(json.loads(item.read_text(encoding="utf-8")))
        for item in coverage_files
    )
    validate_global_coverage(manifests, identities)
    registry_classes = {
        item["id"]: item["representation_class"] for item in entity_records
    }
    for manifest in manifests:
        for node in manifest.covered_nodes:
            if node.representation_class.value != registry_classes[node.node_id]:
                raise ValueError(f"coverage representation drift: {manifest.domain}:{node.node_id}")
    return {
        "status":"PASS",
        "domains":sorted(domain_files),
        "global_identities":sorted(REQUIRED_GLOBAL_IDENTITIES),
        "entity_count":len(identities),
        "validated_manifest_count":len(manifests),
    }


def build_parser() -> argparse.ArgumentParser:
    parser=argparse.ArgumentParser(prog="elba-world",description="ELBA WORLD V3 nonofficial inspection and contract validation")
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("version",help="print implementation version")
    hashing=sub.add_parser("canonical-hash",help="hash one JSON value from the command line");hashing.add_argument("json_value")
    sub.add_parser("validate-resources",help="validate packaged global causal-presence resources")
    sub.add_parser("diagnostic-info",help="report authority-neutral runtime capabilities")
    return parser


def main(argv: list[str] | None = None) -> int:
    args=build_parser().parse_args(argv)
    if args.command=="version": print(__version__)
    elif args.command=="canonical-hash": print(canonical_sha256(json.loads(args.json_value)))
    elif args.command=="validate-resources": print(json.dumps(validate_resources(),sort_keys=True,separators=(",",":")))
    elif args.command=="diagnostic-info": print(json.dumps({"version":__version__,"official_execution":False,"activation":False,"qualification_grant":False,"commands":["canonical-hash","diagnostic-info","validate-resources","version"]},sort_keys=True,separators=(",",":")))
    return 0


if __name__=="__main__": raise SystemExit(main())
