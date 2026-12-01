from bancandino.application.ports import TokenService
from bancandino.domain.entities import Account
from bancandino.domain.ports import AccountRepository, UserRepository
from bancandino.application.use_cases.common import current_identity, owned_account


class GetBalance:
    def __init__(self, users: UserRepository, accounts: AccountRepository, tokens: TokenService):
        self.users = users
        self.accounts = accounts
        self.tokens = tokens

    def __call__(self, token: str, account_number: str) -> Account:
        identity = current_identity(self.users, self.tokens, token)
        return owned_account(self.accounts, account_number, identity)
