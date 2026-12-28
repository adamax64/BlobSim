from pydantic import BaseModel, ConfigDict

from data.model.event_type import EventType
from domain.dtos.contender_data_dto import ContenderDataDto
from domain.dtos.blob_dtos.blob_competitor_dto import BlobCompetitorDto
from domain.dtos.league_dto import LeagueDto


EventTypeDto = EventType


class EventDto(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    competitors: list[BlobCompetitorDto]
    contender_data: list[ContenderDataDto]
    league: LeagueDto
    season: int
    round: int
    type: EventTypeDto
    isFinished: bool = False
