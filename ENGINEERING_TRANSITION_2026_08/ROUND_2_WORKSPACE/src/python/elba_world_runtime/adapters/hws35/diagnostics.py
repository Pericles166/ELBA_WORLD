from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Mapping


def compare_inventory(root:str|Path,expected:Mapping[str,str])->dict[str,object]:
    base=Path(root).resolve();added=[];removed=[];modified=[];unchanged=[]
    actual={p.relative_to(base).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(base.rglob("*")) if p.is_file()}
    for path in sorted(set(expected)|set(actual)):
        if path not in expected:added.append(path)
        elif path not in actual:removed.append(path)
        elif expected[path]!=actual[path]:modified.append(path)
        else:unchanged.append(path)
    return{"status":"MATCH" if not(added or removed or modified)else"DRIFT","added":added,"removed":removed,"modified":modified,"unchanged":unchanged,"qualification_inherited":False}
