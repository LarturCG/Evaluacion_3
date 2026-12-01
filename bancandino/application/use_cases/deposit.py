from decimal import Decimal

from bancandino.application.ports import TokenService
from bancandino.domain.errors import BankingError
from bancandino.domain.ports import AccountRepository, UserRepository
from bancandino.application.use_cases.common import current_identity, positive_amount


class Deposit:
    def __init__(self, users: UserRepository, accounts: AccountRepository, tokens: TokenService):
        self.users = users
        self.accounts = accounts
        self.tokens = tokens

    def __call__(self, token: str, account_number: str, amount: Decimal) -> None:
        identity = current_identity(self.users, self.tokens, token)
        if identity.get("role") != "operator":
            raise BankingError(403, "Se requiere un operador bancario")
        self.accounts.deposit(account_number, positive_amount(amount))
