"""Revisiones que recomienda Bambu Lab para la P2S y cuándo toca cada una.

Los plazos salen de su wiki oficial, consultada el 2026-12-29. Cuando dan un
margen («de 3 a 6 meses»), se avisa al principio.
Python puro: no conoce la base de datos ni FastAPI.
"""

from dataclasses import dataclass
from math import ceil

from app.language import Text, t

WIKI = "https://wiki.bambulab.com/en"
GUIDE_URL = f"{WIKI}/p2s/maintenance/period-maintenance"

MONTH = 30  # Días
# A partir de esta parte del plazo, la revisión sale como «pronto».
SOON = 0.85


@dataclass(frozen=True)
class Task:
    """Una revisión. Se mide por días, por horas impresas o por gramos."""

    id: str
    name: Text
    every: Text  # El plazo oficial, en palabras.
    steps: list[Text]
    url: str
    # Días según el uso: intenso (5 h al día o más), normal y ligero (menos de 1 h).
    days: tuple[int, int, int] | None = None
    hours: int | None = None
    grams: int | None = None


CALIBRATE = (
    "Al terminar, haz una calibración completa desde la pantalla.",
    "When you finish, run a full calibration from the screen.",
)
TURN_OFF = (
    "Espera a que se enfríe y apaga la impresora.",
    "Wait for the printer to cool down and turn it off.",
)

TASKS = [
    Task(
        id="ejes-xy",
        name=(
            "Limpiar y lubricar los ejes X e Y",
            "Clean and lubricate the X and Y axes",
        ),
        every=(
            "Cada 1, 2 o 3 meses, según lo que imprimas al día",
            "Every 1, 2 or 3 months, depending on how much you print per day",
        ),
        steps=[
            (
                "Limpia las barras con un paño sin pelusa y alcohol.",
                "Clean the rods with a lint-free cloth and alcohol.",
            ),
            (
                "En el eje X, pon 1 o 2 gotas de aceite cada 5 cm en la guía de "
                "arriba y en la de abajo. No uses grasa.",
                "On the X axis, put 1 or 2 drops of oil every 5 cm on the top and "
                "bottom rails. Do not use grease.",
            ),
            (
                "Mueve el cabezal despacio de lado a lado de 3 a 5 veces y retira "
                "el aceite que sobre.",
                "Move the toolhead slowly from side to side 3 to 5 times and wipe "
                "off any excess oil.",
            ),
            (
                "Las barras traseras no suelen necesitar aceite.",
                "The rear rods do not usually need oil.",
            ),
            CALIBRATE,
            (
                "Si imprimes ABS o ASA, revisa el eje X cada semana.",
                "If you print ABS or ASA, check the X axis every week.",
            ),
        ],
        url=f"{WIKI}/p2s/maintenance/lubricate-x-y-z-axis",
        days=(1 * MONTH, 2 * MONTH, 3 * MONTH),
    ),
    Task(
        id="eje-z",
        name=("Limpiar y lubricar el eje Z", "Clean and lubricate the Z axis"),
        every=(
            "Cada 3, 4 o 5 meses, según lo que imprimas al día",
            "Every 3, 4 or 5 months, depending on how much you print per day",
        ),
        steps=[
            (
                "Limpia los tres husillos y las barras con un paño sin pelusa y "
                "alcohol.",
                "Clean the three lead screws and the rods with a lint-free cloth "
                "and alcohol.",
            ),
            (
                "Pon grasa en los tres husillos.",
                "Put grease on the three lead screws.",
            ),
            (
                "Pon aceite en las barras laterales y un poco en los rodamientos "
                "de abajo. No te pases: el exceso puede dar problemas.",
                "Put oil on the side rods and a little on the lower bearings. Do "
                "not overdo it: too much can cause problems.",
            ),
            (
                "Sube y baja la placa del todo de 3 a 5 veces para repartirlo.",
                "Move the plate all the way up and down 3 to 5 times to spread it.",
            ),
            CALIBRATE,
        ],
        url=f"{WIKI}/p2s/maintenance/lubricate-x-y-z-axis",
        days=(3 * MONTH, 4 * MONTH, 5 * MONTH),
    ),
    Task(
        id="poleas",
        name=("Lubricar las poleas de las correas", "Lubricate the belt pulleys"),
        every=(
            "Cada 3 a 6 meses, o antes si hacen ruido",
            "Every 3 to 6 months, or sooner if they make noise",
        ),
        steps=[
            TURN_OFF,
            (
                "Pon 1 o 2 gotas de aceite donde la correa toca cada polea: "
                "tensores, delanteras, laterales y traseras.",
                "Put 1 or 2 drops of oil where the belt touches each pulley: "
                "tensioners, front, side and rear.",
            ),
            (
                "Mueve el cabezal con cuidado por todo el recorrido.",
                "Carefully move the toolhead through its full range.",
            ),
            (
                "Para los ejes de las poleas hay que desmontar piezas: sigue la guía.",
                "The pulley shafts require removing parts: follow the guide.",
            ),
            CALIBRATE,
        ],
        url=f"{WIKI}/p2s/maintenance/idler-pulley-lubrication",
        days=(3 * MONTH, 3 * MONTH, 3 * MONTH),
    ),
    Task(
        id="boquilla",
        name=(
            "Limpiar la boquilla por dentro (cold pull)",
            "Clean the inside of the nozzle (cold pull)",
        ),
        every=(
            "Al menos una vez al mes, sobre todo si cambias de tipo de filamento",
            "At least once a month, especially if you switch filament types",
        ),
        steps=[
            (
                "En la pantalla, entra en Toolbox y elige Nozzle Cold Pull "
                "Maintenance.",
                "On the screen, open Toolbox and choose Nozzle Cold Pull Maintenance.",
            ),
            (
                "Sigue sus pasos: calienta la boquilla, la purga y la enfría.",
                "Follow its steps: it heats the nozzle, purges it and cools it down.",
            ),
            (
                "Saca el filamento cuando te lo pida.",
                "Pull the filament out when it tells you to.",
            ),
            (
                "Si sale con restos o manchas, repítelo.",
                "If it comes out with residue or stains, repeat it.",
            ),
        ],
        url=f"{WIKI}/p2s/maintenance/cold-pull-maintenance-hotend",
        days=(MONTH, MONTH, MONTH),
    ),
    Task(
        id="desecante",
        name=("Revisar el desecante del AMS", "Check the AMS desiccant"),
        every=(
            "Cada 4 a 6 semanas, o antes si cambia de color",
            "Every 4 to 6 weeks, or sooner if it changes color",
        ),
        steps=[
            (
                "Mira el color del desecante: indica si ya está lleno de humedad.",
                "Look at the color of the desiccant: it shows whether it is full "
                "of moisture.",
            ),
            (
                "Si lo está, cámbialo o sécalo antes de volver a usarlo.",
                "If it is, replace it or dry it before using it again.",
            ),
            (
                "Limpia los restos de filamento con una brocha suave.",
                "Clean off filament debris with a soft brush.",
            ),
        ],
        url=f"{WIKI}/ams-2-pro/maintenance/basic-maintenance",
        days=(28, 28, 28),
    ),
    Task(
        id="cortador",
        name=(
            "Revisar la cuchilla que corta el filamento",
            "Check the filament cutter blade",
        ),
        every=("Cada 8 a 12 bobinas", "Every 8 to 12 spools"),
        steps=[
            (
                "Comprueba si la cuchilla está desgastada y cámbiala si no corta bien.",
                "Check whether the blade is worn and replace it if it does not cut "
                "well.",
            ),
            (
                "Con filamentos abrasivos, como los de fibra de carbono, revísala "
                "a partir de 4 bobinas.",
                "With abrasive filaments, such as carbon fiber ones, check it "
                "after 4 spools.",
            ),
        ],
        url=GUIDE_URL,
        grams=8000,
    ),
    Task(
        id="filtro",
        name=(
            "Cambiar el filtro de carbón activo",
            "Replace the activated carbon filter",
        ),
        every=("Cada 1440 horas de impresión", "Every 1440 printing hours"),
        steps=[
            (
                "Está dentro del panel derecho de la cámara.",
                "It is inside the right panel of the chamber.",
            ),
            (
                "Quita la tapa y cambia el filtro.",
                "Remove the cover and replace the filter.",
            ),
            (
                "Si la tapa está sucia, lávala y espera a que se seque del todo.",
                "If the cover is dirty, wash it and wait until it is completely dry.",
            ),
        ],
        url=f"{WIKI}/p2s/maintenance/replace-air-filter",
        hours=1440,
    ),
]


# Unidades de los plazos: (una, varias).
DAYS = (("día", "day"), ("días", "days"))
HOURS = (
    ("hora de impresión", "printing hour"),
    ("horas de impresión", "printing hours"),
)
SPOOLS = (("bobina", "spool"), ("bobinas", "spools"))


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
            return usage.days / limit, _overdue(-left)
        if left == 0:
            return 1, t("Toca hoy", "Due today")
        return usage.days / limit, _left(left, DAYS)

    if task.hours is not None:
        progress = usage.hours / task.hours
        left = ceil(task.hours - usage.hours)
        text = _left(left, HOURS)
    else:
        progress = usage.grams / task.grams
        # Se muestra en kilos: uno es una bobina normal.
        text = _left(ceil((task.grams - usage.grams) / 1000), SPOOLS)
    return progress, t("Toca ya", "Due now") if progress >= 1 else text


def _count(number: int, unit: tuple[Text, Text]) -> str:
    """«1 día», «3 días»."""
    one, many = unit
    return f"{number} {t(*(one if number == 1 else many))}"


def _overdue(days: int) -> str:
    count = _count(days, DAYS)
    return t(f"Tocaba hace {count}", f"Was due {count} ago")


def _left(number: int, unit: tuple[Text, Text]) -> str:
    count = _count(number, unit)
    return t(f"{'Queda' if number == 1 else 'Quedan'} {count}", f"{count} left")
