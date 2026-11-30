from sqlalchemy.orm import Session


class BaseRepository:
    """
    Queries on the session of the caller's transaction

    The caller owns the session: it commits or rolls back and closes it, a repository never does.
    """

    def __init__(self, session: Session):
        self._session: Session = session
