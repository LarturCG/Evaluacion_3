from bancandino.application.ports import TokenService
from bancandino.domain.entities import Transaction
from bancandino.domain.ports import AccountRepository, UserRepository
from bancandino.application.use_cases.common import current_identity, owned_account


class GetHistory:
    def __init__(self, users: UserRepository, accounts: AccountRepository, tokens: TokenService):
        self.users = users
        self.accounts = accounts
        self.tokens = tokens

    def __call__(
        self,
        token: str,
        account_number: str,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Transaction]:
        identity = current_identity(self.users, self.tokens, token)
        owned_account(self.accounts, account_number, identity)
        return list(self.accounts.get_history(account_number, limit, offset))
