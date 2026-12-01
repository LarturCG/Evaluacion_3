import re

from bancandino.application.ports import PasswordHasher
from bancandino.domain.errors import BankingError
from bancandino.domain.ports import RegistrationRepository


class RegisterClient:
    def __init__(self, repository: RegistrationRepository, passwords: PasswordHasher):
        self.repository = repository
        self.passwords = passwords

    def __call__(self, username: str, password: str, email: str) -> str:
        if not username.strip() or len(username) > 80:
            raise BankingError(422, "Nombre de usuario inválido")
        if len(password) < 12 or len(password) > 128:
            raise BankingError(422, "La contraseña debe tener entre 12 y 128 caracteres")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise BankingError(422, "Correo electrónico inválido")
        try:
            return self.repository.create_client(username, self.passwords.hash(password), email)
        except ValueError as error:
            raise BankingError(400, str(error)) from error
