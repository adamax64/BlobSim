import random
from typing import List
from sqlalchemy.orm import Session

from data.db.db_engine import transactional
from data.model.event import Event
from data.persistence.blob_repository import get_all_by_ids
from data.persistence.event_repository import (
    get_event_by_date,
    get_event_by_id as repository_get_event_by_id,
    get_previous_event_by_league_id_and_season,
    save_event,
)
from data.model.contender_data import ContenderData
from data.persistence.contender_data_repository import save_all_contender_data
from domain.dtos.contender_data_dto import ContenderDataDto
from domain.dtos.blob_dtos.blob_competitor_dto import BlobCompetitorDto
from domain.dtos.event_dto import EventDto
from domain.dtos.state_dto import StateDto
from domain.exceptions.event_not_found_exception import EventNotFoundException
from domain.exceptions.no_current_event_exception import NoCurrentEventException
from domain.item_service import apply_pre_event_items
from domain.news_services.news_service import add_ongoing_event_news
from domain.sim_data_service import get_current_calendar, get_sim_time
from domain.utils.blob_utils import format_blob_name, get_blob_appearance
from domain.utils.contender_data_utils import snapshot_states, snapshot_traits
from domain.utils.league_utils import map_league_to_dto
from domain.utils.sim_time_utils import get_season, convert_to_sim_time
from domain.utils.translation_utils import build_translations_dto, get_translation_text


@transactional
def get_or_start_event(
    session: Session, league_id: int, is_event_concluded: bool
) -> EventDto:
    """Get the current event or start a new one if there is none"""

    current_calendar_event = get_current_calendar(session)
    if current_calendar_event is None:
        raise NoCurrentEventException()
    time = get_sim_time(session)
    event = get_event_by_date(session, time)

    if event is None:
        season = get_season(time)
        previous_event = get_previous_event_by_league_id_and_season(
            session, league_id, season
        )
        current_round = 1 if previous_event is None else previous_event.round + 1
        event_type = current_calendar_event.event_type
        event = save_event(
            session,
            Event(
                league_id=league_id,
                date=time,
                season=season,
                round=current_round,
                type=event_type,
            ),
        )

        # Record each competitor, including the states and traits they have at the start.
        competitors = _get_competitors(session, event, is_event_concluded)
        for competitor in competitors:
            apply_pre_event_items(competitor.id, session)
        players_by_id = {player.id: player for player in event.league.players}
        for player in players_by_id.values():
            session.refresh(player)
        contender_data = []
        for competitor in competitors:
            player = players_by_id.get(competitor.id)
            contender_data.append(
                ContenderData(
                    event_id=event.id,
                    blob_id=competitor.id,
                    scores=[],
                    states=snapshot_states(player) if player is not None else [],
                    traits=snapshot_traits(player) if player is not None else [],
                )
            )
        random.shuffle(contender_data)
        save_all_contender_data(session, contender_data)
        session.refresh(event)
        add_ongoing_event_news(
            get_translation_text(build_translations_dto(event.league.name)),
            event.round,
            event.type,
            session,
        )

    contender_data = [
        ContenderDataDto(blob_id=data_item.blob_id, scores=data_item.scores)
        for data_item in event.contender_data
    ]

    competitors = _get_competitors(session, event, is_event_concluded)

    return EventDto(
        id=event.id,
        league=map_league_to_dto(event.league, competitors),
        contender_data=contender_data,
        competitors=competitors,
        season=event.season,
        round=event.round,
        type=event.type,
        isFinished=current_calendar_event.concluded,
    )


@transactional
def get_event_by_id(
    event_id: int, session: Session, check_date: bool = False
) -> EventDto:
    """Get event by id"""
    event = repository_get_event_by_id(session, event_id)
    is_event_concluded = event.date < get_sim_time(session)
    if event is None:
        raise EventNotFoundException()
    if check_date and is_event_concluded:
        raise NoCurrentEventException()

    contender_data = [
        ContenderDataDto(blob_id=data_item.blob_id, scores=data_item.scores)
        for data_item in event.contender_data
    ]

    competitors = _get_competitors(session, event, is_event_concluded)
    return EventDto(
        id=event.id,
        league=map_league_to_dto(event.league, competitors),
        contender_data=contender_data,
        competitors=competitors,
        season=event.season,
        round=event.round,
        type=event.type,
        isFinished=False,
    )


def _get_competitors(
    session: Session, event: Event, is_event_concluded: bool
) -> List[BlobCompetitorDto]:
    if not is_event_concluded:
        return [_map_competitor(player) for player in event.league.players]

    blob_ids = set([data_item.blob_id for data_item in event.contender_data])
    blobs = get_all_by_ids(session, blob_ids)
    return [_map_competitor(blob) for blob in blobs]


def _map_competitor(blob) -> BlobCompetitorDto:
    return BlobCompetitorDto(
        id=blob.id,
        name=format_blob_name(blob),
        strength=blob.strength,
        speed=blob.speed,
        appearance=get_blob_appearance(blob),
        states=[
            StateDto(
                type=state.type,
                effect_until=convert_to_sim_time(state.effect_until),
            )
            for state in blob.states
        ],
        element=blob.element,
    )
