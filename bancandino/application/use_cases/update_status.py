from bancandino.application.ports import TokenService
from bancandino.domain.errors import BankingError
from bancandino.domain.ports import AccountRepository, UserRepository
from bancandino.application.use_cases.common import current_identity, owned_account


class UpdateAccountStatus:
    def __init__(self, users: UserRepository, accounts: AccountRepository, tokens: TokenService):
        self.users = users
        self.accounts = accounts
        self.tokens = tokens

    def __call__(self, token: str, account_number: str, status: str) -> None:
        identity = current_identity(self.users, self.tokens, token)
        if status not in {"ACTIVE", "FROZEN"}:
            raise BankingError(422, "Estado de cuenta inválido")
        account = owned_account(self.accounts, account_number, identity)
        if account.status == "FROZEN" and status == "ACTIVE" and identity.get("role") != "operator":
            raise BankingError(403, "Solo un operador puede reactivar una cuenta congelada")
        self.accounts.update_account_status(account_number, account.client_id, status)
