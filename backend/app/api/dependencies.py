"""Piezas que comparten las rutas."""

from collections.abc import Iterator
from decimal import Decimal
from typing import Annotated

from fastapi import Depends, Request
from pydantic import Field, StringConstraints
from sqlalchemy.orm import Session


def get_session(request: Request) -> Iterator[Session]:
    """Abre una transacción para cada petición.

    Si la ruta termina bien, se guardan los cambios; si falla, se deshacen.
    """
    # expire_on_commit=False permite devolver los datos después de guardarlos.
    with Session(request.app.state.engine, expire_on_commit=False) as session:
        with session.begin():
            yield session


# scope="function" guarda los cambios ANTES de enviar la respuesta. Así la
# interfaz nunca recibe un «correcto» de algo que aún podría fallar.
SessionDep = Annotated[Session, Depends(get_session, scope="function")]

# Texto obligatorio: sin espacios sobrantes y con un tamaño razonable.
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
# Gramos: de 0 a 100 kg y con dos decimales como máximo.
Grams = Annotated[Decimal, Field(ge=0, le=100_000, decimal_places=2)]
