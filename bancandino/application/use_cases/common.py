from decimal import Decimal, InvalidOperation
from typing import Mapping

from bancandino.domain.entities import Account
from bancandino.domain.errors import BankingError
from bancandino.domain.ports import AccountRepository, UserRepository
from bancandino.application.ports import TokenService


def current_identity(users: UserRepository, tokens: TokenService, token: str) -> dict[str, int | str]:
    identity = tokens.decode(token)
    client_id = identity.get("client_id")
    if not isinstance(client_id, int):
        raise BankingError(401, "Token inválido")
    client = users.get_client(client_id)
    if client is None or identity.get("role") != client.role:
        raise BankingError(401, "Token inválido")
    return {"client_id": client.id, "role": client.role}


def owned_account(
    repository: AccountRepository,
    account_number: str,
    identity: Mapping[str, object],
) -> Account:
    account = repository.get_account(account_number)
    if account is None:
        raise BankingError(404, "Cuenta no encontrada")
    if account.client_id != identity["client_id"] and identity.get("role") != "operator":
        raise BankingError(403, "Esta cuenta no te pertenece")
    return account


def positive_amount(amount: Decimal) -> Decimal:
    try:
        value = Decimal(str(amount))
    except (InvalidOperation, ValueError) as error:
        raise BankingError(422, "Monto inválido") from error
    if not value.is_finite() or value <= 0 or value.as_tuple().exponent < -2:
        raise BankingError(422, "El monto debe ser positivo y tener máximo dos decimales")
    return value
