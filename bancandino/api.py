from contextlib import asynccontextmanager
from dataclasses import dataclass
import os

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import URL

from bancandino.application import BankingService
from bancandino.application.ports import PasswordHasher, TokenService
from bancandino.application.routes import create_router
from bancandino.domain.errors import BankingError
from bancandino.domain.ports import BankRepository
from bancandino.infrastructure.persistence.postgres_repository import SqlAlchemyBankRepository
from bancandino.infrastructure.security.jwt_tokens import JwtTokenService
from bancandino.infrastructure.security.passwords import Argon2PasswordService


@dataclass(frozen=True)
class Settings:
    database_user: str
    database_password: str
    database_host: str
    database_port: int
    database_name: str
    jwt_secret: str
    operator_username: str | None = None
    operator_password: str | None = None

    @classmethod
    def from_environment(cls) -> "Settings":
        values = {
            "POSTGRES_USER": os.getenv("POSTGRES_USER"),
            "POSTGRES_PASSWORD": os.getenv("POSTGRES_PASSWORD"),
            "POSTGRES_HOST": os.getenv("POSTGRES_HOST"),
            "POSTGRES_DB": os.getenv("POSTGRES_DB"),
            "JWT_SECRET": os.getenv("JWT_SECRET"),
        }
        missing = [key for key, value in values.items() if not value]
        if missing:
            raise RuntimeError(f"Faltan variables de configuración obligatorias: {', '.join(missing)}")
        secret = values["JWT_SECRET"]
        if len(secret.encode("utf-8")) < 32:
            raise RuntimeError("JWT_SECRET debe contener al menos 32 bytes")
        operator_username = os.getenv("BANK_OPERATOR_USERNAME") or None
        operator_password = os.getenv("BANK_OPERATOR_PASSWORD")
        if bool(operator_username) != bool(operator_password):
            raise RuntimeError("BANK_OPERATOR_USERNAME y BANK_OPERATOR_PASSWORD deben configurarse juntos")
        return cls(
            database_user=values["POSTGRES_USER"],
            database_password=values["POSTGRES_PASSWORD"],
            database_host=values["POSTGRES_HOST"],
            database_port=int(os.getenv("POSTGRES_PORT", "5432")),
            database_name=values["POSTGRES_DB"],
            jwt_secret=secret,
            operator_username=operator_username,
            operator_password=operator_password,
        )

    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.database_user,
            password=self.database_password,
            host=self.database_host,
            port=self.database_port,
            database=self.database_name,
        )


def create_app(
    repository: BankRepository | None = None,
    token_service: TokenService | None = None,
    password_hasher: PasswordHasher | None = None,
    settings: Settings | None = None,
) -> FastAPI:
    owns_repository = repository is None
    if owns_repository:
        settings = settings or Settings.from_environment()
        repository = SqlAlchemyBankRepository(settings.database_url())
    if repository is None:
        raise RuntimeError("Se requiere un repositorio bancario")
    if token_service is None:
        if settings is None:
            settings = Settings.from_environment()
        token_service = JwtTokenService(settings.jwt_secret)
    password_hasher = password_hasher or Argon2PasswordService()
    service = BankingService(
        repository,
        password_hasher,
        token_service,
        users=getattr(repository, "user_repository", repository),
        accounts=getattr(repository, "account_repository", repository),
        registrations=repository,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if owns_repository:
            repository.initialize()
            if settings.operator_username and settings.operator_password:
                service.create_operator(settings.operator_username, settings.operator_password)
        try:
            yield
        finally:
            if owns_repository:
                repository.close()

    app = FastAPI(title="Bancandino Core", lifespan=lifespan)
    app.state.banking_service = service

    @app.exception_handler(BankingError)
    async def banking_error_handler(_, error: BankingError):
        return JSONResponse(status_code=error.status_code, content={"detail": error.detail})

    app.include_router(create_router(service))

    return app
