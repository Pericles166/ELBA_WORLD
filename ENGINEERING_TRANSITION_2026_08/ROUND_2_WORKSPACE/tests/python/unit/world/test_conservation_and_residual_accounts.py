from __future__ import annotations

import pytest

from elba_world_runtime.conservation import AccountMovement, ConservationContract, require_conservation, validate_conservation


def test_conservation_and_residual_accounts():
    contract=ConservationContract("grain","tonne",1e-9,100,permitted_external_sources=frozenset({"market"}))
    movements=(AccountMovement("m1","grain",10,"tonne","farm","market"),AccountMovement("m2","grain",5,"tonne",None,"market",True))
    report=validate_conservation(contract,movements)
    assert report.passed and report.residual==0
    # A one-sided, non-boundary sink is an unbalanced residual.  An ordinary
    # farm-to-market transfer has both a debit and credit and is conserved.
    bad=validate_conservation(contract,(AccountMovement("m","grain",3,"tonne","farm",None),))
    with pytest.raises(ValueError,match="residual"):require_conservation(bad)


def test_undeclared_boundary_source_rejected():
    contract=ConservationContract("grain","tonne",0,0)
    with pytest.raises(ValueError,match="undeclared external source"):validate_conservation(contract,(AccountMovement("m","grain",1,"tonne",None,"unknown",True),))
