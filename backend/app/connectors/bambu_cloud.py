"""Lee tu historial de impresiones de la nube de Bambu Lab.

Seguridad:
- No se pide la contraseña: se entra con un código que llega por correo.
- El correo y el código solo están en memoria mientras se usan. El pase que
  devuelve Bambu Lab lo guarda Windows (token_store.py).
- Solo habla con api.bambulab.com, por conexión cifrada, y solo lee.
- Los errores nunca incluyen lo enviado ni lo recibido.

Bambu Lab no documenta esta API: puede cambiar sin avisar.
"""

import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

import httpx2 as httpx
from pydantic import AwareDatetime, BaseModel, ValidationError

from app.connectors.token_store import delete_token, read_token, save_token
from app.db.models import PrintResult
from app.domain.colors import color_name
from app.domain.consumption import Consumption, StockError
from app.language import t

API = "https://api.bambulab.com"
LOGIN = "/v1/user-service/user/login"
SEND_CODE = "/v1/user-service/user/sendemail/code"
TASKS = "/v1/user-service/my/tasks"

PAGE_SIZE = 100
MAX_PAGES = 200  # Freno por si la nube no dejara de enviar páginas.

# Los demás estados son de trabajos en curso: se traerán cuando terminen.
RESULTS = {2: PrintResult.SUCCESS, 3: PrintResult.FAILED}


class CloudError(StockError):
    """Fallo con un mensaje escrito por nosotros, sin datos privados."""


class NotConnectedError(CloudError):
    """No hay pase de acceso o Bambu Lab ya no lo acepta."""


class RejectedDataError(CloudError):
    """Bambu Lab ha entendido la petición, pero no acepta el correo o el código."""


@dataclass(frozen=True)
class ImportedJob:
    """Un trabajo ya convertido a nuestros datos."""

    id: str
    name: str
    started_at: datetime | None
    finished_at: datetime
    result: PrintResult
    consumptions: list[Consumption]


class CloudFilament(BaseModel):
    """Un filamento de un trabajo. Solo se declara lo que usamos."""

    filamentType: str | None = None
    targetColor: str | None = None  # Rojo, verde, azul y opacidad: «FFFFFFFF».
    weight: Decimal = Decimal(0)


class CloudTask(BaseModel):
    """Un trabajo tal como lo envía Bambu Lab."""

    id: int
    title: str | None = None
    startTime: AwareDatetime | None = None
    endTime: AwareDatetime
    status: int
    weight: Decimal = Decimal(0)  # Gramos previstos, con la purga incluida.
    amsDetailMapping: list[CloudFilament] | None = None


# --- Peticiones ---


def _open_client() -> httpx.Client:
    # Al no seguir redirecciones, los datos no pueden acabar en otra dirección.
    return httpx.Client(base_url=API, timeout=30, follow_redirects=False)


def _ask(client: httpx.Client, method: str, path: str, **options) -> dict:
    """Hace una petición y devuelve la respuesta, o un error que se entienda."""
    try:
        response = client.request(method, path, **options)
    except httpx.HTTPError:
        # «from None» descarta el error original, que contiene la petición.
        raise CloudError(
            t(
                "No hay conexión con Bambu Lab. Comprueba tu conexión a internet.",
                "Cannot reach Bambu Lab. Check your internet connection.",
            )
        ) from None
    if response.status_code == 401:
        raise NotConnectedError(
            t(
                "Bambu Lab no ha aceptado el acceso.",
                "Bambu Lab did not accept the access.",
            )
        )
    if response.status_code == 400:
        raise RejectedDataError(
            t(
                "Bambu Lab no acepta ese dato. Revísalo.",
                "Bambu Lab did not accept that. Please check it.",
            )
        )
    if response.status_code in (403, 429):
        raise CloudError(
            t(
                "Bambu Lab ha rechazado la petición por seguridad o por hacer "
                "demasiadas seguidas. Prueba dentro de un rato.",
                "Bambu Lab rejected the request, for security or because there were "
                "too many in a row. Try again in a while.",
            )
        )
    if (code := response.status_code) != 200:
        raise CloudError(
            t(
                f"Bambu Lab ha respondido con un error (código {code}).",
                f"Bambu Lab replied with an error (code {code}).",
            )
        )
    try:
        data = response.json() if response.content else {}
    except ValueError:
        data = None
    if not isinstance(data, dict):
        raise CloudError(
            t(
                "La respuesta de Bambu Lab no tiene el formato esperado.",
                "The reply from Bambu Lab is not in the expected format.",
            )
        )
    return data


def send_code(email: str) -> None:
    """Pide a Bambu Lab que envíe un código al correo de la cuenta."""
    with _open_client() as client:
        _ask(client, "POST", SEND_CODE, json={"email": email, "type": "codeLogin"})


def log_in(email: str, code: str) -> None:
    """Cambia el código por un pase de acceso y lo guarda en Windows."""
    with _open_client() as client:
        try:
            data = _ask(client, "POST", LOGIN, json={"account": email, "code": code})
        except (RejectedDataError, NotConnectedError):
            raise CloudError(
                t(
                    "El código no es correcto o ha caducado. Cierra esta ventana "
                    "para pedir otro.",
                    "The code is wrong or has expired. Close this window to get "
                    "another one.",
                )
            ) from None
    token = data.get("accessToken")
    if not token:
        raise CloudError(
            t(
                "Bambu Lab no ha dado acceso. Puede que tu cuenta use una aplicación "
                "de verificación en dos pasos, que Bambu Tracker no admite.",
                "Bambu Lab did not grant access. Your account may use a two-step "
                "verification app, which Bambu Tracker does not support.",
            )
        )
    save_token(token)


def is_connected() -> bool:
    return read_token() is not None


def download_jobs() -> tuple[list[ImportedJob], int]:
    """Descarga el historial entero, del primer trabajo al último.

    Devuelve los trabajos terminados y cuántos se han quedado fuera, por estar
    en curso o porque les falta algún dato.
    """
    token = read_token()
    if token is None:
        raise NotConnectedError(
            t(
                "Conecta primero tu cuenta de Bambu Lab.",
                "Connect your Bambu Lab account first.",
            )
        )
    try:
        with _open_client() as client:
            client.headers["Authorization"] = f"Bearer {token}"
            tasks, total = _download_tasks(client)
    except NotConnectedError:
        delete_token()  # Ya no sirve: así la interfaz vuelve a pedir el código.
        raise NotConnectedError(
            t(
                "Tu acceso a Bambu Lab ha caducado. Vuelve a conectar tu cuenta.",
                "Your Bambu Lab access has expired. Connect your account again.",
            )
        ) from None

    jobs = [job for task in tasks if (job := _to_job(task))]
    return jobs, max(total, len(tasks)) - len(jobs)


def _download_tasks(client: httpx.Client) -> tuple[list[dict], int]:
    """Pide las páginas del historial hasta que no llega nada nuevo."""
    tasks: dict[object, dict] = {}  # Por identificador, para no repetir ninguno.
    total = 0
    params: dict[str, object] = {"limit": PAGE_SIZE}
    for _ in range(MAX_PAGES):
        data = _ask(client, "GET", TASKS, params=params)
        page = data.get("hits")
        if page is None and data.get("total") == 0:
            page = []  # Una cuenta sin trabajos.
        if not isinstance(page, list):
            raise CloudError(
                t(
                    "El historial de Bambu Lab ha cambiado de formato.",
                    "The Bambu Lab history has changed its format.",
                )
            )
        if isinstance(data.get("total"), int):
            total = data["total"]

        known = len(tasks)
        for task in page:
            if isinstance(task, dict) and task.get("id") is not None:
                tasks.setdefault(task["id"], task)
        if len(tasks) == known:
            break
        # «after» pide los trabajos anteriores al último que ha llegado.
        params["after"] = list(tasks)[-1]
    return list(tasks.values()), total


# --- Conversión a nuestros datos ---


def _to_job(data: dict) -> ImportedJob | None:
    """Convierte un trabajo, o devuelve None si no ha terminado o está incompleto.

    Un trabajo raro no debe impedir que se traigan los demás.
    """
    try:
        task = CloudTask.model_validate(data)
        if task.status not in RESULTS:
            return None
        return ImportedJob(
            # El prefijo evita coincidir con los trabajos añadidos a mano.
            id=f"nube-{task.id}",
            name=(task.title or "").strip()[:200] or t("Sin nombre", "Unnamed"),
            started_at=task.startTime,
            finished_at=task.endTime,
            result=RESULTS[task.status],
            consumptions=_consumptions(task),
        )
    except (ValidationError, StockError):
        return None


def _consumptions(task: CloudTask) -> list[Consumption]:
    consumptions = [
        _to_consumption(filament)
        for filament in task.amsDetailMapping or []
        if filament.weight > 0
    ]
    # Sin detalle solo se sabe el total: la bobina se elige al descontar.
    return consumptions or [
        Consumption(
            t("Filamento sin identificar", "Unidentified filament"), task.weight
        )
    ]


def _to_consumption(filament: CloudFilament) -> Consumption:
    material = (filament.filamentType or "").strip() or t("Filamento", "Filament")
    if not re.fullmatch(r"[0-9a-fA-F]{8}", filament.targetColor or ""):
        return Consumption(material, filament.weight)
    # Se quita la opacidad, que son los dos últimos dígitos.
    color_hex = f"#{filament.targetColor[:6].lower()}"
    return Consumption(
        f"{material} {color_name(color_hex)}", filament.weight, color_hex
    )
