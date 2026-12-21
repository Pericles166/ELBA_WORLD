from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...agency import AgencyEpisode


def project_actors(episodes: tuple["AgencyEpisode", ...], slot_map: dict[str, str]) -> dict[str, object]:
    projected = {}
    for slot, episode_id in sorted(slot_map.items()):
        matching = [item for item in episodes if item.agency_episode_id == episode_id and item.active]
        if len(matching) != 1: raise ValueError("legacy actor slot must bind one active agency episode")
        episode = matching[0]
        projected[slot] = {"entity_id":episode.entity_id,"representation_id":episode.representation_id,"office_or_mandate_id":episode.office_or_mandate_id,"authority_scope":sorted(episode.authority_scope),"projection_authority":"DERIVED_NONAUTHORITATIVE"}
    return projected
