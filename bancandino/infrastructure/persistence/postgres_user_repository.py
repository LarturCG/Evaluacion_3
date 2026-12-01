from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from bancandino.domain.entities import Client
from bancandino.infrastructure.persistence.models import ClientRow


class SqlAlchemyUserRepository:
    def __init__(self, sessions: sessionmaker):
        self.sessions = sessions

    def get_client_by_username(self, username: str) -> Client | None:
        with self.sessions() as session:
            row = session.scalar(select(ClientRow).where(ClientRow.username == username))
            return self._client(row) if row else None

    def get_client(self, client_id: int) -> Client | None:
        with self.sessions() as session:
            row = session.get(ClientRow, client_id)
            return self._client(row) if row else None

    def ensure_operator(self, username: str, password_hash: str) -> None:
        with self.sessions.begin() as session:
            existing = session.scalar(select(ClientRow).where(ClientRow.username == username))
            if existing is not None and existing.role != "operator":
                raise ValueError("El usuario configurado para operador ya pertenece a un cliente")

            session.execute(
                update(ClientRow)
                .where(ClientRow.role == "operator", ClientRow.username != username)
                .values(role="customer")
            )
            if existing is None:
                session.add(ClientRow(
                    username=username,
                    password_hash=password_hash,
                    email=f"{username}@localhost",
                    role="operator",
                ))
            else:
                existing.password_hash = password_hash

    @staticmethod
    def add_customer(session: Session, username: str, password_hash: str, email: str) -> ClientRow:
        client = ClientRow(username=username, password_hash=password_hash, email=email, role="customer")
        session.add(client)
        session.flush()
        return client

    @staticmethod
    def _client(row: ClientRow) -> Client:
        return Client(row.id, row.username, row.password_hash, row.email, row.role)
