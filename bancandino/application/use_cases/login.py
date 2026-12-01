from bancandino.application.ports import PasswordHasher, TokenService
from bancandino.domain.errors import BankingError
from bancandino.domain.ports import UserRepository


class Login:
    def __init__(self, users: UserRepository, passwords: PasswordHasher, tokens: TokenService):
        self.users = users
        self.passwords = passwords
        self.tokens = tokens

    def __call__(self, username: str, password: str) -> str:
        client = self.users.get_client_by_username(username)
        if client is None or not self.passwords.verify(client.password_hash, password):
            raise BankingError(401, "Credenciales incorrectas")
        return self.tokens.issue(client)
