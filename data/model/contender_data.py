from sqlalchemy import JSON, Column, Double, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship

from data.db.db_engine import Base


class ContenderData(Base):
    """Per-blob record for one event: scores plus the states and traits at event start."""

    __tablename__ = "contender_data"
    __table_args__ = {"schema": "BCS"}

    id = Column(Integer, primary_key=True)
    event_id = Column(Integer, ForeignKey("BCS.events.id"))
    event = relationship("Event", back_populates="contender_data")
    blob_id = Column(Integer, ForeignKey("BCS.blobs.id"))
    blob = relationship("Blob", backref="contender_data")
    scores = Column(ARRAY(Double))
    # Snapshots taken when the event starts. None means the row predates recording.
    states = Column(JSON, nullable=True)
    traits = Column(JSON, nullable=True)
