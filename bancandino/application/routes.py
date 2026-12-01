from decimal import Decimal

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field

from bancandino.application.banking_service import BankingService


class RegisterRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=12, max_length=128)
    email: str = Field(min_length=3, max_length=254)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)


class TransferRequest(BaseModel):
    from_account: str
    to_account: str
    amount: Decimal = Field(gt=0, allow_inf_nan=False, decimal_places=2)


class StatusRequest(BaseModel):
    status: str


class DepositRequest(BaseModel):
    to_account: str
    amount: Decimal = Field(gt=0, allow_inf_nan=False, decimal_places=2)


def create_router(service: BankingService) -> APIRouter:
    router = APIRouter()

    def access_token(authorization: str | None) -> str:
        if authorization is None or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Token faltante")
        token = authorization[7:].strip()
        if not token:
            raise HTTPException(status_code=401, detail="Token inválido")
        return token

    @router.post("/api/clients/register")
    def register_client(request: RegisterRequest):
        account_number = service.register(request.username, request.password, request.email)
        return {"message": "Cliente registrado", "account": account_number}

    @router.post("/api/clients/login")
    def login(request: LoginRequest):
        token = service.login(request.username, request.password)
        return {"access_token": token, "type": "Bearer"}

    @router.get("/api/clients/me")
    def get_my_profile(authorization: str | None = Header(None)):
        client, accounts = service.profile(access_token(authorization))
        return {
            "profile": {"username": client.username, "email": client.email},
            "accounts": [(account.account_number, float(account.balance), account.status) for account in accounts],
        }

    @router.get("/api/clients/profile_backup")
    def get_profile_backup(authorization: str | None = Header(None)):
        client, accounts = service.profile(access_token(authorization))
        return {
            "profile": {"username": client.username, "email": client.email},
            "accounts": [(account.account_number, float(account.balance), account.status) for account in accounts],
        }

    @router.get("/api/accounts/{account_number}/balance")
    def get_balance(
        account_number: str,
        authorization: str | None = Header(None),
    ):
        account = service.balance(access_token(authorization), account_number)
        return {"account": account.account_number, "balance": float(account.balance), "status": account.status}

    @router.put("/api/accounts/{account_number}/status")
    def update_status(
        account_number: str,
        req: StatusRequest,
        authorization: str | None = Header(None),
    ):
        service.update_status(access_token(authorization), account_number, req.status)
        return {"message": f"Cuenta {account_number} ahora esta {req.status}"}

    @router.get("/api/accounts/{account_number}/history")
    def get_history(
        account_number: str,
        authorization: str | None = Header(None),
        limit: int = Query(100, ge=1, le=100),
        offset: int = Query(0, ge=0),
    ):
        transactions = service.history(access_token(authorization), account_number, limit, offset)
        return {
            "transactions": [
                (item.id, item.from_account, item.to_account, float(item.amount), item.type, item.date)
                for item in transactions
            ]
        }

    @router.post("/api/transactions/transfer")
    def transfer_money(transfer: TransferRequest, authorization: str | None = Header(None)):
        token = access_token(authorization)
        service.transfer(token, transfer.from_account, transfer.to_account, transfer.amount)
        return {"status": "success", "message": "Transferencia completada"}

    @router.post("/api/transactions/deposit")
    def deposit_money(transfer: DepositRequest, authorization: str | None = Header(None)):
        token = access_token(authorization)
        service.deposit(token, transfer.to_account, transfer.amount)
        return {"message": "Depósito en efectivo registrado"}

    return router
