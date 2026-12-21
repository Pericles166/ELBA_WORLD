from __future__ import annotations

from dataclasses import dataclass

from ..core import ObjectRef, content_sha256


@dataclass(frozen=True, slots=True)
class RenderedArtifact:
    media_type: str
    content: str
    content_sha256: str
    product_ref: ObjectRef
    citation_refs: tuple[ObjectRef, ...]


def render_plain_text(product_ref: ObjectRef, sections: tuple[str, ...], citation_refs: tuple[ObjectRef, ...]) -> RenderedArtifact:
    content = "\n\n".join(sections)
    return RenderedArtifact("text/plain; charset=utf-8", content, content_sha256(content), product_ref, citation_refs)
