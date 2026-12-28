from sqlalchemy.orm import Session

from data.db.db_engine import transactional
from data.model.contender_data import ContenderData


@transactional
def save_contender_data(session: Session, contender_data: ContenderData):
    session.add(contender_data)
    session.commit()


@transactional
def get_contender_data_by_event_and_blob(
    session: Session, event_id: int, blob_id: int
) -> ContenderData | None:
    return (
        session.query(ContenderData)
        .filter_by(event_id=event_id, blob_id=blob_id)
        .first()
    )


@transactional
def get_all_contender_data_by_event(session: Session, event_id: int) -> list[ContenderData]:
    return session.query(ContenderData).filter_by(event_id=event_id).all()


@transactional
def save_all_contender_data(session: Session, contender_data: list[ContenderData]):
    session.add_all(contender_data)
    session.commit()
