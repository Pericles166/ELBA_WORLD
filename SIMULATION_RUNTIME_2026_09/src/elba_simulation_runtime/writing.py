"""Deterministic SR-5 draft writers over observation-only capabilities.

The writers accept exactly ``WritingObservationBatch``.  They have no import or
handle for simulation state, traces, checkpoints, results, source payloads, or
EHS, and all products remain nonofficial drafts without publication authority.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from typing import Final

from .observation import (
    NOT_CONNECTED,
    ContentReference,
    WritingObservation,
    WritingObservationBatch,
    _fixed,
    _parse_date,
    _require_date,
    _require_exact_fields,
    _require_identifier,
    _require_sha256,
    _require_string,
    canonical_sha256,
    strict_json_loads,
)


ARTIFACT_SCHEMA: Final = "elba.simulation-runtime.draft-writing-artifact.v1"
_ARTIFACT_KINDS: Final = frozenset(
    {"DAILY_LOG", "ANNUAL_CHRONICLE", "HISTORICAL_ANALYSIS"}
)
_DRAFT_LIMITATIONS: Final = (
    "SIMULATION_DERIVED_DIAGNOSTIC",
    "NONOFFICIAL",
    "DIAGNOSTIC_OBSERVATION_SUMMARIES_ONLY",
    "SOURCES_NOT_MATERIALIZED",
    "NOT_ADMITTED_TO_EHS",
    "NO_MATERIALIZED_V3_SOURCE_ACCESS_OR_OBSERVATION",
    "NO_HISTORICAL_SOURCE_OR_EVIDENCE_ADMISSION",
    "NO_PUBLICATION_OR_AUTHORITY",
)


@dataclass(frozen=True, slots=True)
class DraftSection:
    """One content section with explicit observation citations."""

    section_id: str
    heading: str
    text: str
    observation_refs: tuple[ContentReference, ...]

    def __post_init__(self) -> None:
        _require_identifier(self.section_id, "section_id")
        _require_string(self.heading, "heading")
        _require_string(self.text, "text")
        refs = tuple(self.observation_refs)
        if not refs or any(type(item) is not ContentReference for item in refs):
            raise TypeError("sections require exact observation references")
        if any(item.kind != "diagnostic-observation" for item in refs):
            raise ValueError("section citations must reference diagnostic observations")
        if len(refs) != len(set(refs)):
            raise ValueError("duplicate observation citation in section")
        object.__setattr__(self, "observation_refs", tuple(sorted(refs)))

    def to_dict(self) -> dict[str, object]:
        return {
            "section_id": self.section_id,
            "heading": self.heading,
            "text": self.text,
            "observation_refs": [item.to_dict() for item in self.observation_refs],
        }

    @classmethod
    def from_dict(cls, value: object) -> "DraftSection":
        fields = _require_exact_fields(
            value,
            frozenset({"section_id", "heading", "text", "observation_refs"}),
            "draft section",
        )
        if not isinstance(fields["observation_refs"], list):
            raise TypeError("observation_refs must be a JSON array")
        return cls(
            section_id=fields["section_id"],
            heading=fields["heading"],
            text=fields["text"],
            observation_refs=tuple(
                ContentReference.from_dict(item) for item in fields["observation_refs"]
            ),
        )


@dataclass(frozen=True, slots=True)
class DraftWritingArtifact:
    """Content-bound output that can never claim publication or authority."""

    artifact_id: str
    kind: str
    title: str
    coverage_start: date
    coverage_end: date
    information_cutoff: date
    input_batch_ref: ContentReference
    writer_id: str
    sections: tuple[DraftSection, ...]
    schema: str = field(default=ARTIFACT_SCHEMA, init=False)
    status: str = field(default="DRAFT_NONOFFICIAL", init=False)
    official: bool = field(default=False, init=False)
    publication_status: str = field(default="NOT_REQUESTED", init=False)
    authority_status: str = field(default="NONE", init=False)
    ehs_status: str = field(default=NOT_CONNECTED, init=False)
    raw_world_truth_exposed: bool = field(default=False, init=False)
    limitations: tuple[str, ...] = field(default=_DRAFT_LIMITATIONS, init=False)

    def __post_init__(self) -> None:
        _require_identifier(self.artifact_id, "artifact_id")
        if self.kind not in _ARTIFACT_KINDS:
            raise ValueError(f"unsupported writing artifact kind: {self.kind!r}")
        _require_string(self.title, "title")
        _require_date(self.coverage_start, "coverage_start")
        _require_date(self.coverage_end, "coverage_end")
        _require_date(self.information_cutoff, "information_cutoff")
        if self.coverage_start > self.coverage_end:
            raise ValueError("writing coverage is reversed")
        if self.information_cutoff < self.coverage_start:
            raise ValueError("information cutoff predates writing coverage")
        if type(self.input_batch_ref) is not ContentReference:
            raise TypeError("input_batch_ref must be an exact ContentReference")
        if self.input_batch_ref.kind != "writing-observation-batch":
            raise ValueError("writing artifact must bind an observation-only batch")
        _require_identifier(self.writer_id, "writer_id")
        sections = tuple(self.sections)
        if not sections or any(type(item) is not DraftSection for item in sections):
            raise TypeError("writing artifacts require exact non-empty DraftSection values")
        identities = [item.section_id for item in sections]
        if len(identities) != len(set(identities)):
            raise ValueError("duplicate draft section identity")
        object.__setattr__(
            self, "sections", tuple(sorted(sections, key=lambda item: item.section_id))
        )

    @property
    def observation_refs(self) -> tuple[ContentReference, ...]:
        return tuple(
            sorted(
                {
                    reference
                    for section in self.sections
                    for reference in section.observation_refs
                }
            )
        )

    def _content_dict(self) -> dict[str, object]:
        return {
            "schema": self.schema,
            "artifact_id": self.artifact_id,
            "kind": self.kind,
            "title": self.title,
            "coverage_start": self.coverage_start.isoformat(),
            "coverage_end": self.coverage_end.isoformat(),
            "information_cutoff": self.information_cutoff.isoformat(),
            "input_batch_ref": self.input_batch_ref.to_dict(),
            "writer_id": self.writer_id,
            "sections": [item.to_dict() for item in self.sections],
            "observation_refs": [item.to_dict() for item in self.observation_refs],
            "status": self.status,
            "official": self.official,
            "publication_status": self.publication_status,
            "authority_status": self.authority_status,
            "ehs_status": self.ehs_status,
            "raw_world_truth_exposed": self.raw_world_truth_exposed,
            "limitations": list(self.limitations),
        }

    @property
    def content_sha256(self) -> str:
        return canonical_sha256(self._content_dict())

    def to_dict(self) -> dict[str, object]:
        result = self._content_dict()
        result["content_sha256"] = self.content_sha256
        return result

    def to_json(self, *, indent: int | None = None) -> str:
        return json.dumps(
            self.to_dict(),
            allow_nan=False,
            ensure_ascii=False,
            indent=indent,
            separators=None if indent is not None else (",", ":"),
            sort_keys=True,
        )

    @classmethod
    def from_dict(cls, value: object) -> "DraftWritingArtifact":
        fields = _require_exact_fields(
            value,
            frozenset(
                {
                    "schema",
                    "artifact_id",
                    "kind",
                    "title",
                    "coverage_start",
                    "coverage_end",
                    "information_cutoff",
                    "input_batch_ref",
                    "writer_id",
                    "sections",
                    "observation_refs",
                    "status",
                    "official",
                    "publication_status",
                    "authority_status",
                    "ehs_status",
                    "raw_world_truth_exposed",
                    "limitations",
                    "content_sha256",
                }
            ),
            "draft writing artifact",
        )
        for name, expected in (
            ("schema", ARTIFACT_SCHEMA),
            ("status", "DRAFT_NONOFFICIAL"),
            ("official", False),
            ("publication_status", "NOT_REQUESTED"),
            ("authority_status", "NONE"),
            ("ehs_status", NOT_CONNECTED),
            ("raw_world_truth_exposed", False),
        ):
            _fixed(fields[name], expected, name)
        if fields["limitations"] != list(_DRAFT_LIMITATIONS):
            raise ValueError("draft limitations are fixed and cannot be weakened")
        supplied_sha256 = _require_sha256(fields["content_sha256"], "content_sha256")
        body = {key: item for key, item in fields.items() if key != "content_sha256"}
        if canonical_sha256(body) != supplied_sha256:
            raise ValueError("draft writing artifact content hash mismatch")
        if not isinstance(fields["sections"], list) or not isinstance(
            fields["observation_refs"], list
        ):
            raise TypeError("sections and observation_refs must be JSON arrays")
        supplied_refs = tuple(
            sorted(ContentReference.from_dict(item) for item in fields["observation_refs"])
        )
        result = cls(
            artifact_id=fields["artifact_id"],
            kind=fields["kind"],
            title=fields["title"],
            coverage_start=_parse_date(fields["coverage_start"], "coverage_start"),
            coverage_end=_parse_date(fields["coverage_end"], "coverage_end"),
            information_cutoff=_parse_date(
                fields["information_cutoff"], "information_cutoff"
            ),
            input_batch_ref=ContentReference.from_dict(fields["input_batch_ref"]),
            writer_id=fields["writer_id"],
            sections=tuple(DraftSection.from_dict(item) for item in fields["sections"]),
        )
        if supplied_refs != result.observation_refs:
            raise ValueError("artifact observation index does not match section citations")
        if result.content_sha256 != supplied_sha256:
            raise ValueError("draft writing artifact is not canonically ordered")
        return result

    @classmethod
    def from_json(cls, payload: str | bytes | bytearray) -> "DraftWritingArtifact":
        return cls.from_dict(strict_json_loads(payload))


def _require_batch(value: object) -> WritingObservationBatch:
    if type(value) is not WritingObservationBatch:
        raise TypeError("writers accept only an exact WritingObservationBatch")
    return value


def _selected(
    batch: WritingObservationBatch,
    predicate,
    label: str,
) -> tuple[WritingObservation, ...]:
    values = tuple(item for item in batch.observations if predicate(item))
    if not values:
        raise ValueError(f"writing batch has no committed observations for {label}")
    return values


def _cutoff(values: tuple[WritingObservation, ...]) -> date:
    return max(item.information_cutoff for item in values)


class DailyLogWriter:
    """Produce one deterministic observation-cited daily log."""

    __slots__ = ()
    writer_id: Final = "sr5.daily-log.v1"

    def write(self, batch: WritingObservationBatch, *, day: date) -> DraftWritingArtifact:
        batch = _require_batch(batch)
        _require_date(day, "day")
        observations = _selected(
            batch,
            lambda item: item.historical_date == day,
            f"day {day.isoformat()}",
        )
        sections = tuple(
            DraftSection(
                section_id=f"entry-{index:04d}",
                heading=item.event_type.replace("_", " ").title(),
                text=item.summary,
                observation_refs=(item.observation_ref,),
            )
            for index, item in enumerate(observations, start=1)
        )
        return DraftWritingArtifact(
            artifact_id=f"daily-log:{day.isoformat()}:{batch.content_sha256[:16]}",
            kind="DAILY_LOG",
            title=f"Daily Log: {day.isoformat()}",
            coverage_start=day,
            coverage_end=day,
            information_cutoff=_cutoff(observations),
            input_batch_ref=batch.batch_ref,
            writer_id=self.writer_id,
            sections=sections,
        )


class AnnualChronicleWriter:
    """Produce a deterministic monthly-organized annual chronicle."""

    __slots__ = ()
    writer_id: Final = "sr5.annual-chronicle.v1"

    def write(self, batch: WritingObservationBatch, *, year: int) -> DraftWritingArtifact:
        batch = _require_batch(batch)
        if isinstance(year, bool) or not isinstance(year, int) or not 1 <= year <= 9999:
            raise ValueError("year must be an integer in [1, 9999]")
        observations = _selected(
            batch, lambda item: item.historical_date.year == year, f"year {year:04d}"
        )
        sections: list[DraftSection] = []
        for month in sorted({item.historical_date.month for item in observations}):
            monthly = tuple(
                item for item in observations if item.historical_date.month == month
            )
            sections.append(
                DraftSection(
                    section_id=f"month-{month:02d}",
                    heading=f"{year:04d}-{month:02d}",
                    text="\n".join(item.summary for item in monthly),
                    observation_refs=tuple(item.observation_ref for item in monthly),
                )
            )
        return DraftWritingArtifact(
            artifact_id=f"annual-chronicle:{year:04d}:{batch.content_sha256[:16]}",
            kind="ANNUAL_CHRONICLE",
            title=f"Annual Chronicle: {year:04d}",
            coverage_start=date(year, 1, 1),
            coverage_end=date(year, 12, 31),
            information_cutoff=_cutoff(observations),
            input_batch_ref=batch.batch_ref,
            writer_id=self.writer_id,
            sections=tuple(sections),
        )


class HistoricalAnalysisWriter:
    """Produce a bounded draft analysis without asserting evidentiary authority."""

    __slots__ = ()
    writer_id: Final = "sr5.historical-analysis.v1"

    def write(
        self,
        batch: WritingObservationBatch,
        *,
        start_date: date,
        end_date: date,
        question: str,
    ) -> DraftWritingArtifact:
        batch = _require_batch(batch)
        _require_date(start_date, "start_date")
        _require_date(end_date, "end_date")
        question = _require_string(question, "question").strip()
        if start_date > end_date:
            raise ValueError("historical analysis coverage is reversed")
        observations = _selected(
            batch,
            lambda item: start_date <= item.historical_date <= end_date,
            f"span {start_date.isoformat()}..{end_date.isoformat()}",
        )
        sections = tuple(
            DraftSection(
                section_id=f"observation-{index:04d}",
                heading=item.event_type.replace("_", " ").title(),
                text=(
                    f"Question: {question}\n"
                    f"Diagnostic observed record: {item.summary}\n"
                    "Interpretive limit: this nonofficial draft makes no claim "
                    "beyond the cited sanitized observation."
                ),
                observation_refs=(item.observation_ref,),
            )
            for index, item in enumerate(observations, start=1)
        )
        question_sha256 = canonical_sha256({"question": question})
        return DraftWritingArtifact(
            artifact_id=(
                f"historical-analysis:{start_date.isoformat()}:{end_date.isoformat()}:"
                f"{question_sha256[:12]}:{batch.content_sha256[:12]}"
            ),
            kind="HISTORICAL_ANALYSIS",
            title=f"Historical Analysis: {question}",
            coverage_start=start_date,
            coverage_end=end_date,
            information_cutoff=_cutoff(observations),
            input_batch_ref=batch.batch_ref,
            writer_id=self.writer_id,
            sections=sections,
        )
