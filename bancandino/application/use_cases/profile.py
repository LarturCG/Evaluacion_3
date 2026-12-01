from bancandino.application.ports import TokenService
from bancandino.domain.entities import Account, Client
from bancandino.domain.errors import BankingError
from bancandino.domain.ports import AccountRepository, UserRepository
from bancandino.application.use_cases.common import current_identity


class GetProfile:
    def __init__(self, users: UserRepository, accounts: AccountRepository, tokens: TokenService):
        self.users = users
        self.accounts = accounts
        self.tokens = tokens

    def __call__(self, token: str) -> tuple[Client, list[Account]]:
        identity = current_identity(self.users, self.tokens, token)
        client = self.users.get_client(identity["client_id"])
        if client is None:
            raise BankingError(401, "Token inválido")
        return client, list(self.accounts.list_accounts(client.id))
