from datetime import datetime, timedelta, timezone

import jwt

from bancandino.domain.entities import Client
from bancandino.domain.errors import BankingError


class JwtTokenService:
    def __init__(self, secret: str, algorithm: str = "HS256"):
        if len(secret.encode("utf-8")) < 32:
            raise ValueError("JWT_SECRET debe contener al menos 32 bytes")
        self.secret = secret
        self.algorithm = algorithm

    def issue(self, client: Client) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": client.username,
            "client_id": client.id,
            "role": client.role,
            "iat": now,
            "exp": now.replace(microsecond=0) + timedelta(hours=1),
        }
        return jwt.encode(payload, self.secret, algorithm=self.algorithm)

    def decode(self, token: str) -> dict:
        try:
            payload = jwt.decode(token, self.secret, algorithms=[self.algorithm])
            if not isinstance(payload.get("client_id"), int) or not isinstance(payload.get("sub"), str):
                raise jwt.InvalidTokenError("Invalid claims")
            return payload
        except jwt.InvalidTokenError as error:
            raise BankingError(401, "Token inválido") from error
