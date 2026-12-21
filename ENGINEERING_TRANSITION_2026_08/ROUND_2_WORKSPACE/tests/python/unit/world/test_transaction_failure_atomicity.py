from __future__ import annotations

import pytest

from elba_world_runtime.scheduler import ComponentContract,EffectProposal,RuntimeComponent,Scheduler
from elba_world_runtime.transaction import TransactionFailure,WorldTransactionEngine
from .helpers import instant


def test_transaction_failure_atomicity():
    contract=ComponentContract("c","1",frozenset(),frozenset({"x"}),frozenset(),"EVENT")
    def evaluator(p,due,at):return(EffectProposal(at,1,0,"c","a","x","SET",1,"a"),EffectProposal(at,1,0,"c","b","x","SET",2,"b"))
    engine=WorldTransactionEngine(Scheduler((RuntimeComponent(contract,evaluator),)));snapshot={"x":0}
    with pytest.raises(TransactionFailure) as caught:engine.execute(attempt_id="attempt",snapshot_values=snapshot,parent_hash="0"*64,due_items=(),at=instant(),expected_parent_hash="0"*64)
    assert snapshot=={"x":0} and caught.value.receipt.status=="FAILED_ROLLED_BACK"
