from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest

from elba_world_runtime.checkpoint import CheckpointManifest,CheckpointRepository
from .helpers import instant,ref


def manifest(identity,parent=None):
    return CheckpointManifest(identity,"world","branch","DIAGNOSTIC",ref("baseline"),parent,instant(),"2026-08-25T00:00:00Z","1"*64,"2"*64,"3"*64,"4"*64,"5"*64,"6"*64,"7"*64,"8"*64,"9"*64)


def test_checkpoint_parent_compare_and_swap(tmp_path):
    repo=CheckpointRepository(tmp_path);first=repo.commit(manifest("cp1"),expected_parent_hash=None,payloads={"state.json":b"{}"})
    assert repo.current_hash("branch")==first.content_sha256
    with pytest.raises(ValueError,match="PARENT_CHANGED"):repo.commit(manifest("cp2"),expected_parent_hash="f"*64,payloads={})
    second=repo.commit(manifest("cp2",ref("cp1",first.content_sha256)),expected_parent_hash=first.content_sha256,payloads={})
    assert repo.current_hash("branch")==second.content_sha256
    competing=(manifest("cp3",ref("cp2",second.content_sha256)),manifest("cp4",ref("cp2",second.content_sha256)))
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(repo.commit,item,expected_parent_hash=second.content_sha256,payloads={}) for item in competing]
    outcomes=[]
    for future in futures:
        try: outcomes.append(("COMMITTED",future.result().content_sha256))
        except ValueError as error: outcomes.append(("REJECTED",str(error)))
    assert [status for status,_ in outcomes].count("COMMITTED")==1
    assert [status for status,_ in outcomes].count("REJECTED")==1


def test_checkpoint_path_escape_zero_writes(tmp_path):
    repo=CheckpointRepository(tmp_path)
    with pytest.raises(ValueError,match="unsafe branch_id"):repo.commit(manifest("cp1").__class__(**{**manifest("cp1").__dict__,"branch_id":"../escape"}),expected_parent_hash=None,payloads={})
    assert not (tmp_path/"escape").exists()


def test_checkpoint_payload_escape_has_zero_writes(tmp_path):
    repo=CheckpointRepository(tmp_path)
    with pytest.raises(ValueError,match="unsafe checkpoint payload path"):
        repo.commit(manifest("cp1"),expected_parent_hash=None,payloads={"../../escape.json":b"not permitted"})
    assert not (tmp_path/"escape.json").exists()
    assert not (tmp_path/"checkpoints").exists()
    repo=CheckpointRepository(tmp_path/"failure")
    with pytest.raises(TypeError,match="must be bytes"):
        repo.commit(manifest("cp-fail"),expected_parent_hash=None,payloads={"state.bin":object()})
    assert repo.current_hash("branch") is None
    assert not (tmp_path/"failure"/"checkpoints"/"branch"/".cp-fail.staging").exists()
    assert not (tmp_path/"failure"/"checkpoints"/"branch"/"cp-fail").exists()


def test_checkpoint_atomic_commit_supports_windows_extended_length_paths(tmp_path):
    long_root=tmp_path/("d"*80)/("e"*80)/("f"*80)
    repo=CheckpointRepository(long_root)
    assert len(str(repo.root/"checkpoints"/"branch"/"cp-long"/"manifest.json"))>260
    sealed=repo.commit(manifest("cp-long"),expected_parent_hash=None,payloads={"nested/state.json":b"{}"})
    assert repo.current_hash("branch")==sealed.content_sha256
    assert repo.load_manifest("branch","cp-long")["content_sha256"]==sealed.content_sha256
