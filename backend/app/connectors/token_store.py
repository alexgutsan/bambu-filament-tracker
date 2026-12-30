"""Guarda el pase de acceso de Bambu Lab en el Administrador de credenciales de Windows.

Windows lo cifra y solo lo entrega a tu usuario. Queda fuera de la carpeta del
proyecto: no puede acabar en Git, en la base de datos ni en el programa.
"""

import keyring
from keyring.errors import KeyringError

from app.domain.consumption import StockError
from app.language import t

# Nombre con el que aparece en el Administrador de credenciales.
SERVICE = "Bambu Tracker"

# Windows admite unos 1280 caracteres por entrada y el pase puede ser más largo:
# se guarda en trozos numerados (pase 1, pase 2...).
PIECE_SIZE = 1000


def _entry(number: int) -> str:
    return f"pase de Bambu Lab {number}"


def save_token(token: str) -> None:
    delete_token()  # El anterior podía tener más trozos.
    try:
        for number, start in enumerate(range(0, len(token), PIECE_SIZE), 1):
            piece = token[start : start + PIECE_SIZE]
            keyring.set_password(SERVICE, _entry(number), piece)
    except Exception as error:
        delete_token()  # Un pase a medias no sirve.
        # Solo se muestra el tipo de fallo, nunca el pase.
        raise StockError(
            t(
                "Windows no ha podido guardar el acceso a Bambu Lab",
                "Windows could not save the Bambu Lab access",
            )
            + f" ({type(error).__name__})."
        ) from None


def read_token() -> str | None:
    """El pase guardado, o None si no se ha conectado la cuenta."""
    token = ""
    number = 1
    while piece := keyring.get_password(SERVICE, _entry(number)):
        token += piece
        number += 1
    return token or None


def delete_token() -> None:
    number = 1
    try:
        while keyring.get_password(SERVICE, _entry(number)):
            keyring.delete_password(SERVICE, _entry(number))
            number += 1
    except KeyringError:
        raise StockError(
            t(
                "Windows no ha podido borrar el acceso guardado.",
                "Windows could not delete the saved access.",
            )
        ) from None
