from domain.dtos.contender_data_dto import ContenderDataDto
from domain.dtos.blob_dtos.blob_competitor_dto import BlobCompetitorDto
from domain.dtos.event_dto import EventTypeDto
from domain.dtos.event_record_dto import EventRecordDto
from domain.event_record_services.elimination_event_record_service import (
    get_elimination_event_records,
)
from domain.event_record_services.event_type_checks import is_quartered_event
from domain.event_record_services.quartered_event_record_service import (
    get_quartered_event_records,
)
from domain.event_record_services.race_event_records_service import (
    get_endurance_event_records,
    get_sprint_event_records,
)


def get_event_records(
    contender_data: list[ContenderDataDto],
    competitors: list[BlobCompetitorDto],
    event_type: EventTypeDto,
    playback_tick: int = None,
) -> list[EventRecordDto]:
    if is_quartered_event(event_type):
        return get_quartered_event_records(
            contender_data, competitors, event_type, playback_tick
        )
    elif event_type == EventTypeDto.ENDURANCE_RACE:
        return get_endurance_event_records(contender_data, competitors, playback_tick)
    elif event_type == EventTypeDto.SPRINT_RACE:
        return get_sprint_event_records(contender_data, competitors, playback_tick)
    else:
        return get_elimination_event_records(contender_data, competitors, playback_tick)
