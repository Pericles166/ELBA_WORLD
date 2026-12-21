from __future__ import annotations

import pytest

from elba_world_runtime.state import FactStatus, SpecialValue, StateFact, ValidInterval
from .helpers import instant


def make(value,status=FactStatus.ASSERTED): return StateFact("f","a","population",value,ValidInterval(instant()),"2026-08-25T00:00:00Z",status=status)


def test_unknown_zero_absent_not_observed_semantics():
    zero=make(0); absent=make(SpecialValue.ABSENT); unknown=make(SpecialValue.UNKNOWN,FactStatus.UNKNOWN); unseen=make(SpecialValue.NOT_OBSERVED)
    assert len({str(x.value) for x in (zero,absent,unknown,unseen)})==4
    with pytest.raises(ValueError): make(None)
    with pytest.raises(ValueError): make(1,FactStatus.UNKNOWN)
    with pytest.raises(ValueError, match="timezone-aware"):
        StateFact("f", "a", "population", 1, ValidInterval(instant()), "2026-08-25")
    with pytest.raises(ValueError, match="transaction interval end precedes start"):
        StateFact(
            "f",
            "a",
            "population",
            1,
            ValidInterval(instant()),
            "2026-08-25T00:00:01Z",
            transaction_end="2026-08-25T00:00:00Z",
        )
