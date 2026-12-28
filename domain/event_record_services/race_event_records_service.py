from domain.dtos.contender_data_dto import ContenderDataDto
from domain.dtos.blob_dtos.blob_competitor_dto import BlobCompetitorDto
from domain.dtos.event_record_dto import RaceEventRecordDto, SprintEventRecordDto
from domain.utils.league_utils import get_race_duration_by_size


def compute_sprint_finish_time(previous_distance: float, score: float, tick: int, race_length: float) -> float:
    """Return fractional tick time when previous_distance + score reaches race_length"""
    if score > 0:
        remaining = race_length - previous_distance
        return float(tick) + float(remaining) / score
    return float("inf")


def get_endurance_event_records(
    contender_data: list[ContenderDataDto],
    competitors: list[BlobCompetitorDto],
    playback_tick: int = None,
) -> list[RaceEventRecordDto]:
    event_records_by_competitors = {
        competitor.id: RaceEventRecordDto(blob=competitor, distance_records=[])
        for competitor in competitors
    }

    current_tick = (
        playback_tick
        if playback_tick is not None
        else max((len(data_item.scores) for data_item in contender_data), default=0)
    )

    for tick in range(current_tick):
        for data_item in contender_data:
            if len(data_item.scores) > tick:
                competitor = event_records_by_competitors[data_item.blob_id]
                previous_distance = (
                    competitor.distance_records[-1]
                    if len(competitor.distance_records) > 0
                    else 0
                )
                competitor.distance_records.append(
                    previous_distance + data_item.scores[tick]
                )
        if tick == current_tick - 2:
            sorted_competitors = sorted(
                event_records_by_competitors.values(),
                key=_endurance_sort_lambda(),
                reverse=True,
            )
            for i, competitor in enumerate(sorted_competitors):
                competitor.previous_position = i + 1

    return sorted(
        event_records_by_competitors.values(),
        key=_endurance_sort_lambda(),
        reverse=True,
    )


def get_sprint_event_records(
    contender_data: list[ContenderDataDto],
    competitors: list[BlobCompetitorDto],
    playback_tick: int = None,
) -> list[SprintEventRecordDto]:
    """Sprint race ordering: competitors finish when their cumulative distance reaches race length.

    The race length equals the number of distance units given by get_race_duration_by_size(field_size).
    If multiple blobs finish in the same tick, the tie-breaker is the time within that tick they reached the finish:
    (length_left_before_tick) / (score_in_finish_tick). Smaller is earlier.
    """
    event_records_by_competitors = {
        competitor.id: SprintEventRecordDto(blob=competitor, distance_records=[])
        for competitor in competitors
    }

    current_tick = (
        playback_tick
        if playback_tick is not None
        else max((len(data_item.scores) for data_item in contender_data), default=0)
    )
    race_length = get_race_duration_by_size(len(competitors))

    # Build cumulative distances per tick
    for tick in range(current_tick):
        for data_item in contender_data:
            if len(data_item.scores) > tick:
                competitor = event_records_by_competitors[data_item.blob_id]
                previous_distance = (
                    competitor.distance_records[-1]
                    if len(competitor.distance_records) > 0
                    else 0
                )
                # append cumulative distance
                competitor.distance_records.append(
                    previous_distance + data_item.scores[tick]
                )
                # mark as finished if reaching race length in this tick and compute fractional time within the tick
                if (
                    not competitor.is_finished
                    and competitor.distance_records[-1] >= race_length
                ):
                    competitor.time = compute_sprint_finish_time(
                        previous_distance, data_item.scores[tick], tick, race_length
                    )
                    competitor.is_finished = True
        # store previous_position near the end similar to endurance logic
        if tick == current_tick - 2:
            sorted_competitors = sorted(
                event_records_by_competitors.values(),
                key=_sprint_sort_lambda(),
                reverse=False,
            )
            for i, competitor in enumerate(sorted_competitors):
                competitor.previous_position = i + 1

    # Determine final ordering
    current_sorted = sorted(
        event_records_by_competitors.values(), key=_sprint_sort_lambda(), reverse=False
    )

    return current_sorted


def _sprint_sort_lambda():
    """Return a key function that sorts competitors by sprint finish rules.

    With the SprintEventRecordDto properties available we can simplify the key:
      - finished flag (0 finished, 1 not finished)
      - finish time (fractional time smaller is earlier)
    For non-finishers we use -distance so blobs further along sort earlier.
    """

    def key(x: SprintEventRecordDto):
        if x.is_finished:
            return (0, x.time if x.time is not None else float("inf"))
        else:
            # non-finishers sort by negative distance at end of actions
            last_distance = x.distance_records[-1] if len(x.distance_records) > 0 else 0
            return (1, -last_distance)

    return key


def _endurance_sort_lambda():
    return lambda x: x.distance_records[-1] if len(x.distance_records) > 0 else 0
