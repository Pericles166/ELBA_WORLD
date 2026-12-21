from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor

import pytest

from elba_world_runtime.storage import AppendOnlyLedger, ContentAddressedStore, SqliteProjection
from elba_world_runtime.filesystem import native_extended_path


def test_cas_ledger_crash_recovery(tmp_path):
    cas=ContentAddressedStore(tmp_path); digest=cas.put_json({"b":2,"a":1})
    assert cas.put_json({"a":1,"b":2})==digest
    ledger=AppendOnlyLedger(tmp_path,"world"); first=ledger.append({"sha256":digest},"2026-08-25T00:00:00Z","test")
    with open(native_extended_path(ledger.root/".interrupted.tmp"),"w",encoding="utf-8") as stream:stream.write("partial")
    second=ledger.append({"sha256":"1"*64},"2026-08-25T00:00:01Z","test")
    assert second.prior_entry_hash==first.entry_hash and len(ledger.entries())==2
    assert ledger.merkle_root()!="0"*64


def test_cas_concurrent_publication_never_replaces_addressed_content(tmp_path):
    value={"stable":"content","order":[1,2,3]}
    for round_index in range(20):
        round_root=tmp_path/f"cas-round-{round_index:02d}";store=ContentAddressedStore(round_root)
        with ThreadPoolExecutor(max_workers=8) as pool:digests=list(pool.map(lambda _index:store.put_json(value),range(16)))
        assert len(set(digests))==1
        digest=digests[0]
        assert json.loads(store.get_json_bytes(digest))==value
        object_root=round_root/"objects"/"sha256"/digest[:2]
        assert len([entry for entry in os.scandir(native_extended_path(object_root)) if entry.name.endswith(".json")])==1


def test_cas_expected_hash_mismatch_has_no_addressed_write(tmp_path):
    store=ContentAddressedStore(tmp_path)
    with pytest.raises(ValueError,match="CONTENT_MISMATCH"):store.put_json({"value":1},expected_hash="0"*64)
    assert not (tmp_path/"objects").exists()


def test_sqlite_projection_rebuild_is_source_bound(tmp_path):
    projection=SqliteProjection(tmp_path/"projection.sqlite","build-1")
    projection.rebuild(({"object_id":"o","revision_id":"r1","source_sha256":"0"*64,"payload":{"value":1}},))
    assert projection.query("o")[0]["projection_build_id"]=="build-1"
    projection=SqliteProjection(tmp_path/"projection.sqlite","build-2")
    projection.rebuild(({"object_id":"o","revision_id":"r2","source_sha256":"1"*64,"payload":{"value":2}},))
    rows=projection.query("o"); assert len(rows)==1 and rows[0]["revision_id"]=="r2"


def test_ledger_concurrent_append_never_overwrites(tmp_path):
    # Twenty independent ledgers make the Windows publication path exercise
    # 160 contended appends in one deterministic acceptance test.
    for round_index in range(20):
        ledger=AppendOnlyLedger(tmp_path,f"concurrent-{round_index:02d}")
        def append(index):return ledger.append({"round":round_index,"index":index,"sha256":f"{index:064x}"},f"2026-08-25T00:00:{index:02d}Z",f"writer-{index}")
        with ThreadPoolExecutor(max_workers=8) as pool:entries=list(pool.map(append,range(8)))
        recovered=ledger.entries();assert [item.sequence for item in recovered]==list(range(1,9))
        assert len({item.entry_hash for item in entries})==8


def test_ledger_id_traversal_has_zero_writes(tmp_path):
    with pytest.raises(ValueError,match="unsafe ledger_id"):AppendOnlyLedger(tmp_path,"../escape")
    assert not (tmp_path/"ledgers").exists() and not (tmp_path.parent/"escape").exists()


def test_storage_atomic_operations_support_windows_extended_length_paths(tmp_path):
    long_root=tmp_path/("a"*80)/("b"*80)/("c"*80)
    store=ContentAddressedStore(long_root);digest=store.put_json({"long_path":True})
    assert len(str(store._path(digest,blob=False)))>260
    assert json.loads(store.get_json_bytes(digest))=={"long_path":True}

    ledger=AppendOnlyLedger(long_root,"long-ledger")
    entry=ledger.append({"sha256":digest},"2026-08-25T00:00:00Z","long-path-test")
    assert ledger.entries()==(entry,)

    projection=SqliteProjection(long_root/"projection"/"world.sqlite","long-path-build")
    projection.rebuild(({"object_id":"long","revision_id":"r1","source_sha256":digest,"payload":{"ok":True}},))
    assert projection.query("long")[0]["payload"]=={"ok":True}
