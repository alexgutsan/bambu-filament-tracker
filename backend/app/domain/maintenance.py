"""Revisiones que recomienda Bambu Lab para la P2S y cuándo toca cada una.

Los plazos salen de su wiki oficial, consultada el 2026-12-29. Cuando dan un
margen («de 3 a 6 meses»), se avisa al principio.
Python puro: no conoce la base de datos ni FastAPI.
"""

from dataclasses import dataclass
from math import ceil

WIKI = "https://wiki.bambulab.com/en"
GUIDE_URL = f"{WIKI}/p2s/maintenance/period-maintenance"

MONTH = 30  # Días
# A partir de esta parte del plazo, la revisión sale como «pronto».
SOON = 0.85


@dataclass(frozen=True)
class Task:
    """Una revisión. Se mide por días, por horas impresas o por gramos."""

    id: str
    name: str
    every: str  # El plazo oficial, en palabras.
    steps: list[str]
    url: str
    # Días según el uso: intenso (5 h al día o más), normal y ligero (menos de 1 h).
    days: tuple[int, int, int] | None = None
    hours: int | None = None
    grams: int | None = None


CALIBRATE = "Al terminar, haz una calibración completa desde la pantalla."
TURN_OFF = "Espera a que se enfríe y apaga la impresora."

TASKS = [
    Task(
        id="ejes-xy",
        name="Limpiar y lubricar los ejes X e Y",
        every="Cada 1, 2 o 3 meses, según lo que imprimas al día",
        steps=[
            "Limpia las barras con un paño sin pelusa y alcohol.",
            "En el eje X, pon 1 o 2 gotas de aceite cada 5 cm en la guía de arriba "
            "y en la de abajo. No uses grasa.",
            "Mueve el cabezal despacio de lado a lado de 3 a 5 veces y retira el "
            "aceite que sobre.",
            "Las barras traseras no suelen necesitar aceite.",
            CALIBRATE,
            "Si imprimes ABS o ASA, revisa el eje X cada semana.",
        ],
        url=f"{WIKI}/p2s/maintenance/lubricate-x-y-z-axis",
        days=(1 * MONTH, 2 * MONTH, 3 * MONTH),
    ),
    Task(
        id="eje-z",
        name="Limpiar y lubricar el eje Z",
        every="Cada 3, 4 o 5 meses, según lo que imprimas al día",
        steps=[
            "Limpia los tres husillos y las barras con un paño sin pelusa y alcohol.",
            "Pon grasa en los tres husillos.",
            "Pon aceite en las barras laterales y un poco en los rodamientos de "
            "abajo. No te pases: el exceso puede dar problemas.",
            "Sube y baja la placa del todo de 3 a 5 veces para repartirlo.",
            CALIBRATE,
        ],
        url=f"{WIKI}/p2s/maintenance/lubricate-x-y-z-axis",
        days=(3 * MONTH, 4 * MONTH, 5 * MONTH),
    ),
    Task(
        id="poleas",
        name="Lubricar las poleas de las correas",
        every="Cada 3 a 6 meses, o antes si hacen ruido",
        steps=[
            TURN_OFF,
            "Pon 1 o 2 gotas de aceite donde la correa toca cada polea: tensores, "
            "delanteras, laterales y traseras.",
            "Mueve el cabezal con cuidado por todo el recorrido.",
            "Para los ejes de las poleas hay que desmontar piezas: sigue la guía.",
            CALIBRATE,
        ],
        url=f"{WIKI}/p2s/maintenance/idler-pulley-lubrication",
        days=(3 * MONTH, 3 * MONTH, 3 * MONTH),
    ),
    Task(
        id="boquilla",
        name="Limpiar la boquilla por dentro (cold pull)",
        every="Al menos una vez al mes, sobre todo si cambias de tipo de filamento",
        steps=[
            "En la pantalla, entra en Toolbox y elige Nozzle Cold Pull Maintenance.",
            "Sigue sus pasos: calienta la boquilla, la purga y la enfría.",
            "Saca el filamento cuando te lo pida.",
            "Si sale con restos o manchas, repítelo.",
        ],
        url=f"{WIKI}/p2s/maintenance/cold-pull-maintenance-hotend",
        days=(MONTH, MONTH, MONTH),
    ),
    Task(
        id="desecante",
        name="Revisar el desecante del AMS",
        every="Cada 4 a 6 semanas, o antes si cambia de color",
        steps=[
            "Mira el color del desecante: indica si ya está lleno de humedad.",
            "Si lo está, cámbialo o sécalo antes de volver a usarlo.",
            "Limpia los restos de filamento con una brocha suave.",
        ],
        url=f"{WIKI}/ams-2-pro/maintenance/basic-maintenance",
        days=(28, 28, 28),
    ),
    Task(
        id="cortador",
        name="Revisar la cuchilla que corta el filamento",
        every="Cada 8 a 12 bobinas",
        steps=[
            "Comprueba si la cuchilla está desgastada y cámbiala si no corta bien.",
            "Con filamentos abrasivos, como los de fibra de carbono, revísala "
            "a partir de 4 bobinas.",
        ],
        url=GUIDE_URL,
        grams=8000,
    ),
    Task(
        id="filtro",
        name="Cambiar el filtro de carbón activo",
        every="Cada 1440 horas de impresión",
        steps=[
            "Está dentro del panel derecho de la cámara.",
            "Quita la tapa y cambia el filtro.",
            "Si la tapa está sucia, lávala y espera a que se seque del todo.",
        ],
        url=f"{WIKI}/p2s/maintenance/replace-air-filter",
        hours=1440,
    ),
]


@dataclass(frozen=True)
class Usage:
    """Lo que ha trabajado la impresora desde la última revisión."""

    days: int
    hours: float
    grams: float


def check(task: Task, usage: Usage, hours_per_day: float) -> tuple[float, str]:
    """Qué parte del plazo ha pasado (1 es que ya toca) y lo que falta, en texto."""
    if task.days is not None:
        level = 0 if hours_per_day >= 5 else 1 if hours_per_day >= 1 else 2
        limit = task.days[level]
        left = limit - usage.days
        if left < 0:
            return usage.days / limit, f"Tocaba hace {_count(-left, 'día', 'días')}"
        if left == 0:
            return 1, "Toca hoy"
        return usage.days / limit, _left(left, "día", "días")

    if task.hours is not None:
        progress = usage.hours / task.hours
        left = ceil(task.hours - usage.hours)
        text = _left(left, "hora de impresión", "horas de impresión")
    else:
        progress = usage.grams / task.grams
        # Se muestra en kilos: uno es una bobina normal.
        text = _left(ceil((task.grams - usage.grams) / 1000), "bobina", "bobinas")
    return progress, "Toca ya" if progress >= 1 else text


def _count(number: int, one: str, many: str) -> str:
    return f"{number} {one if number == 1 else many}"


def _left(number: int, one: str, many: str) -> str:
    verb = "Queda" if number == 1 else "Quedan"
    return f"{verb} {_count(number, one, many)}"
