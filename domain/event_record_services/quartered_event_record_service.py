from domain.dtos.contender_data_dto import ContenderDataDto
from domain.dtos.blob_dtos.blob_competitor_dto import BlobCompetitorDto
from domain.dtos.event_dto import EventTypeDto
from domain.dtos.event_record_dto import QuarteredEventRecordDto, ScoreDto
from domain.event_record_services.event_type_checks import is_quartered_two_shot_event
from domain.utils.event_utils import get_eliminations


def get_quartered_event_records(
    contender_data: list[ContenderDataDto],
    competitors: list[BlobCompetitorDto],
    event_type: EventTypeDto,
    playback_tick: int = None,
) -> list[QuarteredEventRecordDto]:
    quarter_ends = get_quarter_ends(len(competitors), event_type)

    # Create a mapping from blob_id to BlobCompetitorDto for quick lookup
    blob_map = {blob.id: blob for blob in competitors}
    records = [
        QuarteredEventRecordDto(
            blob=blob_map.get(blob_id),
            quarters=[ScoreDto(), ScoreDto(), ScoreDto(), ScoreDto()],
        )
        for blob_id in blob_map.keys()
    ]
    contender_data_by_blob_id = {data_item.blob_id: data_item for data_item in contender_data}

    current_tick = (
        playback_tick
        if playback_tick is not None
        else sum(len(data_item.scores) for data_item in contender_data)
    )

    quarter = 1
    for tick in range(current_tick + 1):
        quarter = _get_current_quarter(quarter_ends, tick)
        if quarter == 5:
            continue

        quarter_tick = tick if quarter == 1 else tick - quarter_ends[quarter - 2]
        record = _get_current_record(
            records,
            quarter_tick,
            (
                quarter_ends[0]
                if quarter == 1
                else quarter_ends[quarter - 1] - quarter_ends[quarter - 2]
            ),
            event_type,
        )
        # If the tick is the current tick, set the record to current
        if tick == current_tick:
            record.next = True
            for i, record in enumerate(records):
                record.eliminated = _is_eliminated(
                    quarter - 1, len(competitors), i + 1, event_type
                )
            continue

        score = record.quarters[quarter - 1]
        action_score = _get_current_score(
            contender_data_by_blob_id.get(record.blob.id),
            quarter_tick,
            quarter,
            event_type,
            len(competitors),
        )
        if score.score is None or score.score < action_score:
            score.score = action_score
            if tick == current_tick - 1:
                score.personal_best = True
        elif score.score >= action_score and tick == current_tick - 1:
            score.latest_score = action_score
        records.sort(key=_quartered_sort_lambda(quarter - 1), reverse=True)

        if tick + 1 in quarter_ends:
            records[0].quarters[quarter - 1].best = True

        if tick == current_tick - 1:
            record.current = True

    return records


def get_quarter_ends(field_size: int, event_type: EventTypeDto) -> list[int]:
    eliminations = get_eliminations(field_size, event_type)
    multiplyer = 1
    if is_quartered_two_shot_event(event_type):
        multiplyer = 2
    return [
        multiplyer * (field_size),
        multiplyer * (2 * field_size - eliminations),
        multiplyer * (3 * field_size - 3 * eliminations),
        multiplyer * (4 * field_size - 6 * eliminations),
    ]


def _get_current_score(
    contender_data: ContenderDataDto,
    tick: int,
    quarter: int,
    event_type: EventTypeDto,
    field_size: int,
) -> float:
    eliminations = get_eliminations(field_size, event_type)
    quarter_index = quarter - 1
    if is_quartered_two_shot_event(event_type):
        return contender_data.scores[
            (quarter_index) * 2
            + (1 if tick >= field_size - (eliminations * (quarter_index)) else 0)
        ]
    else:
        return contender_data.scores[quarter_index]


def _get_current_record(
    records: list[QuarteredEventRecordDto],
    tick: int,
    quarter_length: int,
    event_type: EventTypeDto,
) -> QuarteredEventRecordDto:
    if is_quartered_two_shot_event(event_type):
        return records[
            int(tick - quarter_length / 2) if tick >= quarter_length / 2 else tick
        ]
    else:
        return records[tick]


def _get_current_quarter(quarter_ends: list[int], tick: int) -> int:
    """Returns the current quarter based on the tick. (1-4)"""
    for i, end in enumerate(quarter_ends):
        if tick < end:
            return i + 1
    return 5


def _quartered_sort_lambda(index: int):
    return lambda x: (
        x.quarters[index].score is not None,
        x.quarters[index].score if x.quarters[index] is not None else -1,
    )


def _is_eliminated(
    quarter: int, field_size: int, position: int, event_type: EventTypeDto
) -> bool:
    eliminations = quarter * get_eliminations(field_size, event_type)
    threshold = field_size - eliminations
    return position > threshold
