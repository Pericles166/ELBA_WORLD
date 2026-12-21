from __future__ import annotations

import json
from importlib.resources import files

from elba_world_runtime.coverage import REQUIRED_DOMAINS,REQUIRED_GLOBAL_IDENTITIES
from elba_world_runtime.cli import validate_resources


def test_global_domain_coverage_manifest():
    root=files("elba_world_runtime").joinpath("resources","global_world_v1")
    domain_files={x.name.removesuffix('.json') for x in root.joinpath('coverage').iterdir() if x.name.endswith('.json')}
    assert domain_files==REQUIRED_DOMAINS
    identities={x['id'] for x in json.loads(root.joinpath('entity_registry.json').read_text(encoding='utf-8'))['entities']}
    assert REQUIRED_GLOBAL_IDENTITIES<=identities
    assert {'qing-china','japan','korea-joseon'}<=identities
    for domain in REQUIRED_DOMAINS:
        data=json.loads(root.joinpath('coverage',domain+'.json').read_text(encoding='utf-8'))
        assert data['covered_nodes'] and data['boundary_interfaces'] and data['residual_accounts'] and data['known_omissions']
    report=validate_resources()
    assert report["validated_manifest_count"]==11 and report["entity_count"]>=27
