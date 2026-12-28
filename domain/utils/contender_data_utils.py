from data.model.blob import Blob
from data.model.state_type import StateType
from data.model.trait_type import TraitType
from domain.dtos.state_dto import StateDto
from domain.dtos.trait_type_dto import TraitTypeDto
from domain.utils.sim_time_utils import convert_to_sim_time


def snapshot_states(blob: Blob) -> list[dict]:
    """Serialize the blob's current states for storage on a contender row."""
    return [
        {"type": state.type.value, "effect_until": int(state.effect_until)}
        for state in (blob.states or [])
    ]


def snapshot_traits(blob: Blob) -> list[str]:
    """Serialize the blob's current traits for storage on a contender row."""
    return [trait.type.value for trait in (blob.traits or [])]


def states_from_snapshot(snapshot: list | None) -> list[StateDto] | None:
    """Rebuild state DTOs from a stored snapshot. None means nothing was recorded."""
    if snapshot is None:
        return None
    return [
        StateDto(
            type=StateType(entry["type"]),
            effect_until=convert_to_sim_time(int(entry["effect_until"])),
        )
        for entry in snapshot
    ]


def traits_from_snapshot(snapshot: list | None) -> list[TraitTypeDto] | None:
    """Rebuild trait DTOs from a stored snapshot. None means nothing was recorded."""
    if snapshot is None:
        return None
    return [TraitTypeDto(entry) for entry in snapshot]
