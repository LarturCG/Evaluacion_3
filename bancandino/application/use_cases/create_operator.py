from bancandino.application.ports import PasswordHasher
from bancandino.domain.ports import UserRepository


class CreateOperator:
    def __init__(self, users: UserRepository, passwords: PasswordHasher):
        self.users = users
        self.passwords = passwords

    def __call__(self, username: str, password: str) -> None:
        if len(password) < 16:
            raise ValueError("BANK_OPERATOR_PASSWORD debe tener al menos 16 caracteres")
        self.users.ensure_operator(username, self.passwords.hash(password))
