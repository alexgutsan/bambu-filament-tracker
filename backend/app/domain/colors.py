"""Nombres de los colores, en español y en inglés.

Pone nombre al color que envía la impresora, como «FFFFFFFF», y reconoce cuándo
dos nombres son el mismo color: «PLA Blanco» y «PLA White».
"""

from app.language import t

# Un nombre puede tener varios tonos de referencia. Los nombres coinciden con los
# que se escriben en las bobinas («PLA Blanco»), para poder proponer la correcta.
COLORS = [
    ("Blanco", "White", "#ffffff"),
    ("Negro", "Black", "#000000"),
    ("Negro", "Black", "#1a1a1a"),
    ("Gris", "Gray", "#8e9089"),
    ("Gris", "Gray", "#5b6066"),
    ("Gris", "Gray", "#c4c8ca"),
    ("Rojo", "Red", "#c12e1f"),
    ("Rojo", "Red", "#ff0000"),
    ("Rojo", "Red", "#8a1a1a"),
    ("Naranja", "Orange", "#ff6a13"),
    ("Naranja", "Orange", "#ff9016"),
    ("Amarillo", "Yellow", "#f4ee2a"),
    ("Amarillo", "Yellow", "#fec600"),
    ("Amarillo", "Yellow", "#f7d959"),
    ("Dorado", "Gold", "#d4af37"),
    ("Dorado", "Gold", "#e4bd68"),
    ("Verde", "Green", "#00ae42"),
    ("Verde", "Green", "#164b35"),
    ("Verde", "Green", "#3f8e43"),
    ("Verde claro", "Light green", "#b5e61d"),
    ("Verde claro", "Light green", "#90ee90"),
    ("Turquesa", "Turquoise", "#00b1b7"),
    ("Azul claro", "Light blue", "#56b7e6"),
    ("Azul claro", "Light blue", "#00bfff"),
    ("Azul claro", "Light blue", "#a3d8e1"),
    ("Azul", "Blue", "#0a2989"),
    ("Azul", "Blue", "#0056b8"),
    ("Azul", "Blue", "#0000ff"),
    ("Morado", "Purple", "#5e43b7"),
    ("Morado", "Purple", "#800080"),
    ("Rosa", "Pink", "#f55a74"),
    ("Rosa", "Pink", "#ffb6c1"),
    ("Rosa", "Pink", "#ec008c"),
    ("Marrón", "Brown", "#6f5034"),
    ("Marrón", "Brown", "#9d432c"),
    ("Beige", "Beige", "#f7e6de"),
    ("Beige", "Beige", "#d3b7a7"),
]

# De inglés a español, en minúsculas. Primero los nombres largos: «light blue» se
# tiene que reconocer antes que «blue».
SAME_COLOR = sorted(
    {(english.casefold(), spanish.casefold()) for spanish, english, _ in COLORS}
    | {("grey", "gris"), ("light grey", "gris claro"), ("light gray", "gris claro")},
    key=lambda names: -len(names[0]),
)


def color_key(filament: str) -> str:
    """Igual para todos los filamentos del mismo material y color.

    No distingue mayúsculas ni idioma: «PLA Negro», «pla negro» y «PLA Black»
    son lo mismo. Así se propone la bobina correcta aunque se cambie de idioma.
    """
    key = filament.casefold()
    for english, spanish in SAME_COLOR:
        # El espacio evita confundir el final de otra palabra con un color.
        if key.endswith(f" {english}"):
            return key.removesuffix(english) + spanish
    return key


def _rgb(color_hex: str) -> tuple[int, int, int]:
    """«#ff6a13» pasa a (255, 106, 19)."""
    return tuple(int(color_hex[i : i + 2], 16) for i in (1, 3, 5))


def _distance(one: str, other: str) -> float:
    """Cuánto se diferencian dos colores a la vista.

    El ojo no distingue igual el rojo, el verde y el azul: esta fórmula, llamada
    «redmean», da a cada uno un peso distinto.
    """
    (r1, g1, b1), (r2, g2, b2) = _rgb(one), _rgb(other)
    red = (r1 + r2) / 2
    return (
        (2 + red / 256) * (r1 - r2) ** 2
        + 4 * (g1 - g2) ** 2
        + (2 + (255 - red) / 256) * (b1 - b2) ** 2
    )


def color_name(color_hex: str) -> str:
    """El nombre del color de referencia más parecido."""
    spanish, english, _ = min(COLORS, key=lambda c: _distance(c[2], color_hex))
    return t(spanish, english)
