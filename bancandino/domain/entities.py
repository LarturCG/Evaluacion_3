from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Client:
    id: int
    username: str
    password_hash: str
    email: str
    role: str


@dataclass(frozen=True)
class Account:
    id: int
    client_id: int
    account_number: str
    balance: Decimal
    status: str


@dataclass(frozen=True)
class Transaction:
    id: int
    from_account: str
    to_account: str
    amount: Decimal
    type: str
    date: str
