from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, sessionmaker

from bancandino.domain.entities import Account, Transaction
from bancandino.domain.errors import BankingError
from bancandino.infrastructure.persistence.models import AccountRow, TransactionRow


class SqlAlchemyAccountRepository:
    def __init__(self, sessions: sessionmaker):
        self.sessions = sessions

    def list_accounts(self, client_id: int) -> list[Account]:
        with self.sessions() as session:
            rows = session.scalars(
                select(AccountRow).where(AccountRow.client_id == client_id).order_by(AccountRow.id)
            )
            return [self._account(row) for row in rows]

    def get_account(self, account_number: str) -> Account | None:
        with self.sessions() as session:
            row = session.scalar(select(AccountRow).where(AccountRow.account_number == account_number))
            return self._account(row) if row else None

    def update_account_status(self, account_number: str, client_id: int, status: str) -> None:
        with self.sessions.begin() as session:
            row = session.scalar(
                select(AccountRow).where(AccountRow.account_number == account_number).with_for_update()
            )
            if row is None:
                raise BankingError(404, "Cuenta no encontrada")
            if row.client_id != client_id:
                raise BankingError(403, "Esta cuenta no te pertenece")
            row.status = status

    def get_history(self, account_number: str, limit: int = 100, offset: int = 0) -> list[Transaction]:
        with self.sessions() as session:
            rows = session.scalars(
                select(TransactionRow)
                .where(or_(TransactionRow.from_account == account_number, TransactionRow.to_account == account_number))
                .order_by(TransactionRow.id)
                .limit(limit)
                .offset(offset)
            )
            return [self._transaction(row) for row in rows]

    def transfer(self, client_id: int, from_account: str, to_account: str, amount: Decimal) -> None:
        with self.sessions.begin() as session:
            rows = session.scalars(
                select(AccountRow)
                .where(AccountRow.account_number.in_([from_account, to_account]))
                .order_by(AccountRow.account_number)
                .with_for_update()
            ).all()
            accounts = {row.account_number: row for row in rows}
            source = accounts.get(from_account)
            target = accounts.get(to_account)
            if source is None:
                raise BankingError(404, "Cuenta origen no existe")
            if source.client_id != client_id:
                raise BankingError(403, "Esta cuenta no te pertenece")
            if source.status != "ACTIVE":
                raise BankingError(400, "Cuenta origen congelada")
            if target is None:
                raise BankingError(404, "Cuenta destino no existe")
            if target.status != "ACTIVE":
                raise BankingError(400, "Cuenta destino no puede recibir fondos")
            if source.balance < amount:
                raise BankingError(400, "Saldo insuficiente")
            source.balance -= amount
            target.balance += amount
            session.add(TransactionRow(
                from_account=from_account,
                to_account=to_account,
                amount=amount,
                type="TRANSFER",
                date=datetime.now(timezone.utc).isoformat(),
            ))

    def deposit(self, account_number: str, amount: Decimal) -> None:
        with self.sessions.begin() as session:
            account = session.scalar(
                select(AccountRow).where(AccountRow.account_number == account_number).with_for_update()
            )
            if account is None:
                raise BankingError(404, "Cuenta destino no existe")
            if account.status != "ACTIVE":
                raise BankingError(400, "Cuenta destino no puede recibir fondos")
            account.balance += amount
            session.add(TransactionRow(
                from_account="CASH",
                to_account=account_number,
                amount=amount,
                type="DEPOSIT",
                date=datetime.now(timezone.utc).isoformat(),
            ))

    @staticmethod
    def add_account(session: Session, client_id: int, account_number: str) -> None:
        session.add(AccountRow(client_id=client_id, account_number=account_number))

    @staticmethod
    def _account(row: AccountRow) -> Account:
        return Account(row.id, row.client_id, row.account_number, row.balance, row.status)

    @staticmethod
    def _transaction(row: TransactionRow) -> Transaction:
        return Transaction(row.id, row.from_account, row.to_account, row.amount, row.type, row.date)
