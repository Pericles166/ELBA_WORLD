from __future__ import annotations
import json
from pathlib import Path

def load_scenario(path): return json.loads(Path(path).read_text(encoding='utf-8'))
def save_scenario(obj,path): Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
