"""Rutas para conectar y desconectar la cuenta de Bambu Lab."""

from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel, Field, SecretStr

from app.connectors import bambu_cloud, token_store

router = APIRouter(prefix="/api/bambu", tags=["Bambu Lab"])

# SecretStr se muestra como «****» si alguna vez acaba en un mensaje o registro.
Secret = Annotated[SecretStr, Field(min_length=1, max_length=200)]


class Connection(BaseModel):
    connected: bool


class CodeRequest(BaseModel):
    email: Secret


class LoginRequest(BaseModel):
    email: Secret
    code: Secret


@router.get("")
def get_connection() -> Connection:
    """Dice si hay un pase guardado, sin enviarlo nunca a la interfaz."""
    return Connection(connected=bambu_cloud.is_connected())


@router.post("/code", status_code=204)
def send_code(data: CodeRequest) -> None:
    bambu_cloud.send_code(data.email.get_secret_value().strip())


@router.post("/login", status_code=204)
def log_in(data: LoginRequest) -> None:
    bambu_cloud.log_in(
        data.email.get_secret_value().strip(), data.code.get_secret_value().strip()
    )


@router.delete("", status_code=204)
def disconnect() -> None:
    """Olvida el pase guardado en este ordenador."""
    token_store.delete_token()
