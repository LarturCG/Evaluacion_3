from decimal import Decimal
from typing import Sequence

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from bancandino.domain.entities import Account, Client, Transaction
from bancandino.infrastructure.persistence.models import Base
from bancandino.infrastructure.persistence.postgres_account_repository import SqlAlchemyAccountRepository
from bancandino.infrastructure.persistence.postgres_user_repository import SqlAlchemyUserRepository


class SqlAlchemyBankRepository:
    """Composes focused repositories and keeps client/account registration atomic."""

    def __init__(self, database_url, connect_args: dict | None = None):
        self.engine = create_engine(database_url, pool_pre_ping=True, connect_args=connect_args or {})
        self.sessions = sessionmaker(self.engine, expire_on_commit=False)
        self.user_repository = SqlAlchemyUserRepository(self.sessions)
        self.account_repository = SqlAlchemyAccountRepository(self.sessions)

    def initialize(self) -> None:
        Base.metadata.create_all(self.engine)
        for index in Base.metadata.tables["transactions"].indexes:
            index.create(self.engine, checkfirst=True)

    def close(self) -> None:
        self.engine.dispose()

    def create_client(self, username: str, password_hash: str, email: str) -> str:
        try:
            with self.sessions.begin() as session:
                client = self.user_repository.add_customer(session, username, password_hash, email)
                account_number = f"1000-2000-900{client.id}"
                self.account_repository.add_account(session, client.id, account_number)
            return account_number
        except IntegrityError as error:
            raise ValueError("Usuario ya existe") from error

    def get_client_by_username(self, username: str) -> Client | None:
        return self.user_repository.get_client_by_username(username)

    def get_client(self, client_id: int) -> Client | None:
        return self.user_repository.get_client(client_id)

    def ensure_operator(self, username: str, password_hash: str) -> None:
        self.user_repository.ensure_operator(username, password_hash)

    def list_accounts(self, client_id: int) -> Sequence[Account]:
        return self.account_repository.list_accounts(client_id)

    def get_account(self, account_number: str) -> Account | None:
        return self.account_repository.get_account(account_number)

    def update_account_status(self, account_number: str, client_id: int, status: str) -> None:
        self.account_repository.update_account_status(account_number, client_id, status)

    def get_history(self, account_number: str, limit: int = 100, offset: int = 0) -> Sequence[Transaction]:
        return self.account_repository.get_history(account_number, limit, offset)

    def transfer(self, client_id: int, from_account: str, to_account: str, amount: Decimal) -> None:
        self.account_repository.transfer(client_id, from_account, to_account, amount)

    def deposit(self, account_number: str, amount: Decimal) -> None:
        self.account_repository.deposit(account_number, amount)
