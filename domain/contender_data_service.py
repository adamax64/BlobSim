from data.db.db_engine import transactional
from data.model.event_type import EventType
from data.persistence.contender_data_repository import (
    get_contender_data_by_event_and_blob,
    get_all_contender_data_by_event,
    save_contender_data,
    save_all_contender_data,
)
from data.persistence.event_repository import get_event_by_id
from domain.dtos.blob_dtos.blob_competitor_dto import BlobCompetitorDto
from domain.record_service import check_and_update_record
from domain.sim_data_service import (
    get_season_temperature,
    get_sim_time,
    get_weather,
    get_wind,
)
from domain.utils.action_utils import (
    compute_event_multiplier_from_contender,
    compute_item_min_score_boost,
    compute_item_skill_multiplier,
    generate_race_score_for_contender,
    get_random_coefficient,
)
from domain.utils.element_utils import compute_element_skill_multipliers
from domain.utils.league_utils import get_race_duration_by_size
from domain.blob_services.blob_update_service import (
    update_blob_speed_by_id,
    update_blob_strength_by_id,
)
from domain.utils.constants import OVERTAKE_EFFECT, SIDE_BY_SIDE_DISTANCE_THRESHOLD


@transactional
def create_contender_data_for_quartered_event(
    contender: BlobCompetitorDto, event_id: int, session
) -> tuple[str, float] | None:
    """
    Generate score and update the contender data for given event and blob.
    Score is based on strength (70%) and speed (30%) attributes.
    Returns tuple of (name, score) if new record, None otherwise.
    """
    current_time = get_sim_time(session)
    multiplier, focused = compute_event_multiplier_from_contender(
        contender, current_time
    )
    skill_multiplier = compute_item_skill_multiplier(contender, current_time)
    min_score_boost = compute_item_min_score_boost(contender, current_time)
    element_strength_multiplier, element_speed_multiplier = (
        compute_element_skill_multipliers(
            contender.element,
            get_weather(session),
            get_wind(session),
            get_season_temperature(session),
        )
    )
    adj_strength = (
        contender.strength * multiplier * skill_multiplier * element_strength_multiplier
    )
    adj_speed = (
        contender.speed * multiplier * skill_multiplier * element_speed_multiplier
    )

    score = (
        adj_strength * get_random_coefficient(focused, min_score_boost) * 0.7
        + adj_speed * get_random_coefficient(focused, min_score_boost) * 0.3
    )

    record = None
    # Get event information to check for records
    event = get_event_by_id(session, event_id)
    if event:
        is_new_record = check_and_update_record(
            event.league_id, event.type, contender.id, score, session
        )
        if is_new_record:
            record = (contender.name, score)

    contender_data = get_contender_data_by_event_and_blob(session, event_id, contender.id)
    contender_data.scores = contender_data.scores + [score]
    save_contender_data(session, contender_data)
    return record


@transactional
def create_contender_data_for_race(
    contenders: list[BlobCompetitorDto], event_id: int, tick: int, session
) -> tuple[str, float] | None:
    """
    Generate score and update the contender data for given event and the corresponding contenders.
    Returns tuple of (name, score) if new record, None otherwise.
    """
    contender_data = get_all_contender_data_by_event(session, event_id)
    contender_data = {data_item.blob_id: data_item for data_item in contender_data}

    if max((len(data_item.scores) for data_item in contender_data.values()), default=0) > tick:
        raise Exception("Contender data already exist for this event and tick")

    current_time = get_sim_time(session)
    weather = get_weather(session)
    wind = get_wind(session)
    season_temperature = get_season_temperature(session)
    race_duration = get_race_duration_by_size(len(contenders))
    max_score = 0
    max_scorer_name = None
    max_scorer_id = None

    event = get_event_by_id(session, event_id)

    # Calculate current positions based on cumulative scores
    current_sums = {
        contender.id: sum(contender_data[contender.id].scores) for contender in contenders
    }
    sorted_contenders = sorted(
        contenders, key=lambda c: current_sums[c.id], reverse=True
    )

    # Calculate slipstream boosts (only if tick > 1)
    boosts = {contender.id: 0.0 for contender in contenders}
    if tick > 1:
        for i, contender in enumerate(sorted_contenders):
            if i == 0:
                boosts[contender.id] = 0.0  # Leader gets no boost
            else:
                ahead = sorted_contenders[i - 1]
                distance = current_sums[ahead.id] - current_sums[contender.id]
                if 0.13 <= distance < 1.0:
                    boost = 1 / (96 * distance + 4) - 0.01
                    boosts[contender.id] = boost
                else:
                    boosts[contender.id] = 0.0

    for contender in contenders:
        if (
            event.type == EventType.SPRINT_RACE
            and sum(contender_data[contender.id].scores) >= race_duration
        ):
            continue

        score = (
            generate_race_score_for_contender(
                contender,
                current_time,
                race_duration,
                tick,
                weather,
                wind,
                season_temperature,
            )
            + boosts[contender.id]
        )
        contender_data[contender.id].scores = contender_data[contender.id].scores + [score]
        if score > max_score:
            max_score = score
            max_scorer_name = contender.name
            max_scorer_id = contender.id

    save_all_contender_data(session, contender_data.values())

    # Apply overtake learning: compare previous positions to current positions
    if tick > 1:
        previous_positions = {c.id: i + 1 for i, c in enumerate(sorted_contenders)}
        current_sums_after = {
            contender.id: sum(contender_data[contender.id].scores) for contender in contenders
        }
        current_sorted = sorted(
            contenders, key=lambda c: current_sums_after[c.id], reverse=True
        )
        for i, contender in enumerate(current_sorted):
            current_position = i + 1
            prev_position = previous_positions.get(contender.id, current_position)
            overtakes = prev_position - current_position
            if overtakes > 0:
                update_blob_speed_by_id(contender.id, overtakes * OVERTAKE_EFFECT)
            elif overtakes < 0:
                update_blob_speed_by_id(contender.id, overtakes * OVERTAKE_EFFECT)
            else:
                # Checking if the blob is side-by-side with the blob ahead or behind
                ahead = current_sorted[i - 1] if i > 0 else None
                behind = current_sorted[i + 1] if i < len(current_sorted) - 1 else None
                if ahead:
                    distance = (
                        current_sums_after[ahead.id] - current_sums_after[contender.id]
                    )
                    if distance <= SIDE_BY_SIDE_DISTANCE_THRESHOLD:
                        update_blob_speed_by_id(contender.id, OVERTAKE_EFFECT)
                        update_blob_strength_by_id(contender.id, OVERTAKE_EFFECT * 0.5)
                        continue  # Skip checking behind if already side-by-side with ahead

                if behind:
                    distance = (
                        current_sums_after[contender.id] - current_sums_after[behind.id]
                    )
                    if distance <= SIDE_BY_SIDE_DISTANCE_THRESHOLD:
                        update_blob_speed_by_id(contender.id, OVERTAKE_EFFECT)
                        update_blob_strength_by_id(contender.id, OVERTAKE_EFFECT * 0.5)

    if event and max_scorer_id:
        is_new_record = check_and_update_record(
            event.league_id, event.type, max_scorer_id, max_score, session
        )
        if is_new_record:
            return max_scorer_name, max_score
    return None


@transactional
def create_contender_data_for_elimination_event(
    contenders: list[BlobCompetitorDto], event_id: int, session
) -> tuple[str, float] | None:
    """Generate score by contender strngth and update the contender data for elimination event."""

    contender_data = get_all_contender_data_by_event(session, event_id)
    contender_data = {data_item.blob_id: data_item for data_item in contender_data}
    max_score = 0
    max_scorer_name = None
    max_scorer_id = None

    for contender in contenders:
        # Apply state-based event modifiers (using states from DTO, no DB fetch)
        current_time = get_sim_time(session)
        multiplier, focused = compute_event_multiplier_from_contender(
            contender, current_time
        )
        skill_multiplier = compute_item_skill_multiplier(contender, current_time)
        min_score_boost = compute_item_min_score_boost(contender, current_time)
        element_strength_multiplier, _ = compute_element_skill_multipliers(
            contender.element,
            get_weather(session),
            get_wind(session),
            get_season_temperature(session),
        )
        adj_strength = (
            contender.strength
            * multiplier
            * skill_multiplier
            * element_strength_multiplier
        )

        score = adj_strength * get_random_coefficient(focused, min_score_boost)
        contender_data[contender.id].scores = contender_data[contender.id].scores + [score]
        if score > max_score:
            max_score = score
            max_scorer_name = contender.name
            max_scorer_id = contender.id
    save_all_contender_data(session, contender_data.values())

    # Get event information to check for records
    event = get_event_by_id(session, event_id)
    if event and max_scorer_id:
        is_new_record = check_and_update_record(
            event.league_id, event.type, max_scorer_id, max_score, session
        )
        if is_new_record:
            return max_scorer_name, max_score
    return None
