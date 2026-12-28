from domain.dtos.contender_data_dto import ContenderDataDto
from domain.dtos.blob_dtos.blob_competitor_dto import BlobCompetitorDto
from domain.dtos.event_record_dto import EliminationEventRecordDto


def get_elimination_event_records(
    contender_data: list[ContenderDataDto],
    competitors: list[BlobCompetitorDto],
    playback_tick: int = None,
) -> list[EliminationEventRecordDto]:
    competitors_by_id = {competitor.id: competitor for competitor in competitors}
    current_tick = (
        playback_tick
        if playback_tick is not None
        else max((len(data_item.scores) for data_item in contender_data), default=0)
    )

    if current_tick == 0:
        return [
            EliminationEventRecordDto(
                blob=competitor, last_score=None, eliminated=False, tick_wins=0
            )
            for competitor in competitors
        ]

    current_tick_contender_data = [
        ContenderDataDto(blob_id=data_item.blob_id, scores=data_item.scores[:current_tick])
        for data_item in contender_data
    ]

    # Calculate tick wins for each blob
    tick_wins_by_blob = {}
    for tick in range(current_tick):
        tick_scores = []
        for data_item in current_tick_contender_data:
            if len(data_item.scores) > tick:
                tick_scores.append((data_item.blob_id, data_item.scores[tick]))
        if tick_scores:
            # Find the winner of this tick (highest score)
            winner_blob_id = max(tick_scores, key=lambda x: x[1])[0]
            tick_wins_by_blob[winner_blob_id] = (
                tick_wins_by_blob.get(winner_blob_id, 0) + 1
            )

    elimination_records = []
    sorted_contender_data = sorted(
        current_tick_contender_data,
        key=(lambda a: (len(a.scores), a.scores[-1])),
        reverse=True,
    )
    for data_item in sorted_contender_data:
        elimination_records.append(
            EliminationEventRecordDto(
                blob=competitors_by_id.get(data_item.blob_id),
                last_score=(
                    None if len(data_item.scores) < current_tick else data_item.scores[-1]
                ),
                eliminated=len(data_item.scores) < current_tick,
                tick_wins=tick_wins_by_blob.get(data_item.blob_id, 0),
            )
        )

    elimination_records[-current_tick].eliminated = True

    return elimination_records
