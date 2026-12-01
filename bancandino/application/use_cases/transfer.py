from decimal import Decimal

from bancandino.application.ports import TokenService
from bancandino.domain.errors import BankingError
from bancandino.domain.ports import AccountRepository, UserRepository
from bancandino.application.use_cases.common import current_identity, positive_amount


class Transfer:
    def __init__(self, users: UserRepository, accounts: AccountRepository, tokens: TokenService):
        self.users = users
        self.accounts = accounts
        self.tokens = tokens

    def __call__(self, token: str, from_account: str, to_account: str, amount: Decimal) -> None:
        identity = current_identity(self.users, self.tokens, token)
        value = positive_amount(amount)
        if from_account == to_account:
            raise BankingError(400, "Las cuentas de origen y destino deben ser distintas")
        self.accounts.transfer(identity["client_id"], from_account, to_account, value)
