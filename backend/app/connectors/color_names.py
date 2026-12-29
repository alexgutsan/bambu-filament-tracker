"""Pone nombre en español al color que envía la impresora, como «FFFFFFFF»."""

# Un nombre puede tener varios tonos de referencia. Los nombres coinciden con los
# que se escriben en las bobinas («PLA Blanco»), para poder proponer la correcta.
COLORS = [
    ("Blanco", "#ffffff"),
    ("Negro", "#000000"),
    ("Negro", "#1a1a1a"),
    ("Gris", "#8e9089"),
    ("Gris", "#5b6066"),
    ("Gris", "#c4c8ca"),
    ("Rojo", "#c12e1f"),
    ("Rojo", "#ff0000"),
    ("Rojo", "#8a1a1a"),
    ("Naranja", "#ff6a13"),
    ("Naranja", "#ff9016"),
    ("Amarillo", "#f4ee2a"),
    ("Amarillo", "#fec600"),
    ("Amarillo", "#f7d959"),
    ("Dorado", "#d4af37"),
    ("Dorado", "#e4bd68"),
    ("Verde", "#00ae42"),
    ("Verde", "#164b35"),
    ("Verde", "#3f8e43"),
    ("Verde claro", "#b5e61d"),
    ("Verde claro", "#90ee90"),
    ("Turquesa", "#00b1b7"),
    ("Azul claro", "#56b7e6"),
    ("Azul claro", "#00bfff"),
    ("Azul claro", "#a3d8e1"),
    ("Azul", "#0a2989"),
    ("Azul", "#0056b8"),
    ("Azul", "#0000ff"),
    ("Morado", "#5e43b7"),
    ("Morado", "#800080"),
    ("Rosa", "#f55a74"),
    ("Rosa", "#ffb6c1"),
    ("Rosa", "#ec008c"),
    ("Marrón", "#6f5034"),
    ("Marrón", "#9d432c"),
    ("Beige", "#f7e6de"),
    ("Beige", "#d3b7a7"),
]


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
    return min(COLORS, key=lambda color: _distance(color[1], color_hex))[0]
