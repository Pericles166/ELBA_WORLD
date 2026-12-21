from __future__ import annotations

from datetime import timedelta
import unittest

from elba_ehs.api.observation_reader import ObservationAccessPolicy, ObservationReader
from elba_ehs.catalog.observations import ObservationBinding
from elba_ehs.catalog.sources import AccessEvent, AuthenticityState, SourceFamily, SourceInstance
from elba_ehs.core import EHSValidationError, object_ref_for

from .fixtures import NOW, ref, sha


class SourceObservationBoundaryTests(unittest.TestCase):
    def test_source_survival_access_and_silence_are_explicit(self) -> None:
        family = SourceFamily(
            "family-1",
            1,
            "official administrative production",
            "unequal archival survival",
            "credentialed archive access",
            "institutional selection bias",
            "excluded populations are under-recorded",
            actor_refs=(ref("entity", "state"),),
            region_refs=(ref("region", "europe"),),
            temporal_scope="1880/1900",
            limitations=("colonial archive asymmetry",),
        )
        family_ref = object_ref_for("source-family", "family-1", 1, family)
        source = SourceInstance(
            "source-1",
            1,
            family_ref,
            (ref("provenance", "archive-catalog"),),
            (ref("custody", "archive"),),
            sha("source-content"),
            NOW - timedelta(days=365 * 130),
            NOW,
            "RESTRICTED_RESEARCH",
            ("no public facsimile",),
            AuthenticityState.CONTESTED,
            (ref("source-silence", "missing-testimony"),),
        )
        self.assertTrue(source.source_silence_refs)
        self.assertEqual(AuthenticityState.CONTESTED, source.authenticity_state)

    def test_omniscient_trace_is_never_ordinary_evidence(self) -> None:
        source_ref = ref("source-instance", "source-1")
        access = AccessEvent(
            "access-1",
            "researcher",
            source_ref,
            NOW,
            "archive reading room",
            ref("authorization", "access"),
            "PARTIAL",
            ("personal data",),
            (ref("custody", "archive"),),
            sha("access-result"),
        )
        access_ref = object_ref_for("access-event", "access-1", 1, access)
        binding = ObservationBinding(
            ref("observation", "observation-1"),
            source_ref,
            access_ref,
            "researcher",
            NOW,
            "1890",
            NOW,
            "manual transcription",
            sha("extraction"),
            "ambiguous marginal note",
            (access_ref,),
        )
        reader = ObservationReader()
        with self.assertRaisesRegex(EHSValidationError, "EHS_OMNISCIENT_EVIDENCE_DENIED"):
            reader.read(
                binding,
                visibility_class="OMNISCIENT_DIAGNOSTIC",
                policy=ObservationAccessPolicy("HISTORIOGRAPHY"),
            )
        self.assertEqual(
            binding,
            reader.read(
                binding,
                visibility_class="OMNISCIENT_DIAGNOSTIC",
                policy=ObservationAccessPolicy("DIAGNOSTIC_BENCHMARK", allow_omniscient_diagnostic=True),
            ),
        )
