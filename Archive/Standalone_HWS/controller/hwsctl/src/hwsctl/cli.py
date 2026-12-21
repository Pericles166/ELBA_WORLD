from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from . import __version__
from .bootstrap import initialize
from .compare import compare_output_dirs
from .config import load_project_config
from .doctor import doctor
from .evidence import verify_evidence_zip
from .errors import HwsCtlError
from .jobs import run_job, validate_job_file
from .qualification import qualify_controller
from .official_policy import qualify_official_mode
from .replay import replay_current
from .status import build_status

def emit(value: Any, as_json: bool) -> None:
    if isinstance(value, (dict, list)):
        print(json.dumps(value, ensure_ascii=False, indent=2))
    else:
        print(value)

def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="hwsctl")
    p.add_argument("--version", action="version", version=f"hwsctl {__version__}")
    p.add_argument("--root", type=Path, default=Path(r"D:\HWS"))
    p.add_argument("--config", type=Path)
    p.add_argument("--json", action="store_true")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("init")
    sub.add_parser("status")
    sub.add_parser("doctor")
    sub.add_parser("qualify-controller")
    sub.add_parser("qualify-official-mode")

    replay = sub.add_parser("replay")
    replay.add_argument("target", choices=["current"])

    vjob = sub.add_parser("validate-job")
    vjob.add_argument("job", type=Path)

    rjob = sub.add_parser("run-job")
    rjob.add_argument("job", type=Path)

    cmp_ = sub.add_parser("compare")
    cmp_.add_argument("--left", type=Path, required=True)
    cmp_.add_argument("--right", type=Path, required=True)

    ev = sub.add_parser("evidence")
    ev_sub = ev.add_subparsers(dest="evidence_command", required=True)
    verify = ev_sub.add_parser("verify")
    verify.add_argument("zip", type=Path)

    return p

def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        config = load_project_config(args.root, args.config)

        if args.command == "init":
            result = initialize(args.root)
        elif args.command == "status":
            result = build_status(config)
        elif args.command == "doctor":
            result = doctor(config)
        elif args.command == "qualify-controller":
            result = qualify_controller(config)
        elif args.command == "qualify-official-mode":
            result = qualify_official_mode(config)
        elif args.command == "replay":
            result = replay_current(config)
        elif args.command == "validate-job":
            result = validate_job_file(config, args.job)
        elif args.command == "run-job":
            result = run_job(config, args.job)
        elif args.command == "compare":
            result = compare_output_dirs(args.left, args.right)
        elif args.command == "evidence" and args.evidence_command == "verify":
            result = verify_evidence_zip(args.zip)
        else:
            raise RuntimeError("unreachable command")

        emit(result, args.json)
        if isinstance(result, dict) and result.get("passed") is False:
            return 1
        return 0

    except HwsCtlError as exc:
        emit(
            {
                "schema": "HWSCTL-ERROR-1",
                "error_type": type(exc).__name__,
                "message": str(exc),
            },
            True,
        )
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
