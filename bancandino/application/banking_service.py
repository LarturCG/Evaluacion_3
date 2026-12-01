from decimal import Decimal

from bancandino.application.ports import PasswordHasher, TokenService
from bancandino.application.use_cases import (
    CreateOperator,
    Deposit,
    GetBalance,
    GetHistory,
    GetProfile,
    Login,
    RegisterClient,
    Transfer,
    UpdateAccountStatus,
)
from bancandino.application.use_cases.common import owned_account, positive_amount
from bancandino.domain.entities import Account, Transaction
from bancandino.domain.ports import (
    AccountRepository,
    BankRepository,
    RegistrationRepository,
    UserRepository,
)


class BankingService:
    """Application facade that preserves a simple interface for routes and tests."""

    def __init__(
        self,
        repository: BankRepository,
        passwords: PasswordHasher,
        tokens: TokenService,
        *,
        users: UserRepository | None = None,
        accounts: AccountRepository | None = None,
        registrations: RegistrationRepository | None = None,
    ):
        self.repository = repository
        self.users = users if users is not None else repository
        self.accounts = accounts if accounts is not None else repository
        registration_repository = registrations if registrations is not None else repository
        self.register_client = RegisterClient(registration_repository, passwords)
        self.login_client = Login(self.users, passwords, tokens)
        self.get_profile = GetProfile(self.users, self.accounts, tokens)
        self.get_balance = GetBalance(self.users, self.accounts, tokens)
        self.get_history = GetHistory(self.users, self.accounts, tokens)
        self.update_account_status = UpdateAccountStatus(self.users, self.accounts, tokens)
        self.transfer_money = Transfer(self.users, self.accounts, tokens)
        self.deposit_money = Deposit(self.users, self.accounts, tokens)
        self.create_bank_operator = CreateOperator(self.users, passwords)

    def register(self, username: str, password: str, email: str) -> str:
        return self.register_client(username, password, email)

    def login(self, username: str, password: str) -> str:
        return self.login_client(username, password)

    def profile(self, token: str):
        return self.get_profile(token)

    def balance(self, token: str, account_number: str) -> Account:
        return self.get_balance(token, account_number)

    def history(
        self,
        token: str,
        account_number: str,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Transaction]:
        return self.get_history(token, account_number, limit, offset)

    def update_status(self, token: str, account_number: str, status: str) -> None:
        self.update_account_status(token, account_number, status)

    def transfer(self, token: str, from_account: str, to_account: str, amount: Decimal) -> None:
        self.transfer_money(token, from_account, to_account, amount)

    def deposit(self, token: str, account_number: str, amount: Decimal) -> None:
        self.deposit_money(token, account_number, amount)

    def create_operator(self, username: str, password: str) -> None:
        self.create_bank_operator(username, password)

    def _owned_account(self, account_number: str, identity: dict) -> Account:
        return owned_account(self.accounts, account_number, identity)

    @staticmethod
    def _positive_amount(amount: Decimal) -> Decimal:
        return positive_amount(amount)
