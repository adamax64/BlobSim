from pydantic import BaseModel, ConfigDict


class ContenderDataDto(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    blob_id: int
    scores: list[float]
