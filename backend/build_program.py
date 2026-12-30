"""Genera el programa de Windows en dist/Bambu Tracker.

    .venv\\Scripts\\python build_program.py             # solo lo genera
    .venv\\Scripts\\python build_program.py --install   # y lo instala aquí

Compila la interfaz, la reúne con Python mediante PyInstaller y comprueba que
el resultado no lleve datos personales. También deja un .zip para compartirlo.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import PyInstaller.__main__

NAME = "Bambu Tracker"
BACKEND = Path(__file__).parent
FRONTEND = BACKEND.parent / "frontend"
OUTPUT = BACKEND.parent / "dist"
PROGRAM = OUTPUT / NAME

# Lo que nunca debe ir dentro: bases de datos, secretos y registros.
FORBIDDEN_FILES = re.compile(r"\.(db|sqlite|env|token|pem|key|log)$|credenciales", re.I)
# Un pase de acceso: tres trozos de letras y números separados por puntos.
TOKEN = re.compile(rb"eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}")


def build_frontend() -> None:
    npm = shutil.which("npm")
    if npm is None:
        sys.exit("Falta Node.js, necesario para compilar la interfaz.")
    subprocess.run([npm, "run", "build"], cwd=FRONTEND, check=True)


def build_program() -> None:
    # Los archivos intermedios van a una carpeta temporal, que se borra sola.
    with TemporaryDirectory() as temporary:
        # Solo los .py: las versiones compiladas guardan rutas de este ordenador.
        migrations = Path(temporary) / "migrations"
        shutil.copytree(
            BACKEND / "app" / "db" / "migrations",
            migrations,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        PyInstaller.__main__.run(
            [
                str(BACKEND / "app" / "desktop.py"),
                f"--name={NAME}",
                f"--icon={BACKEND / 'icon.ico'}",
                "--windowed",  # Sin consola.
                "--noconfirm",  # Sustituye el programa generado antes.
                "--log-level=WARN",
                f"--paths={BACKEND}",
                f"--distpath={OUTPUT}",
                f"--workpath={temporary}",
                f"--specpath={temporary}",
                # Archivos que Python no importa: hay que añadirlos a mano.
                f"--add-data={FRONTEND / 'dist'};frontend",
                f"--add-data={migrations};app/db/migrations",
            ]
        )


def find_private_data(folder: Path) -> list[str]:
    """Archivos que no deberían estar en el programa. Solo dice cuáles son."""
    # --get-all da el correo de este proyecto y también el general del ordenador:
    # el del proyecto puede ser el anónimo de GitHub.
    git = ["git", "config", "--get-all", "user.email"]
    emails = subprocess.run(git, cwd=BACKEND, capture_output=True).stdout.split()
    private = [*emails, str(Path.home()).encode()]

    suspects = []
    for path in folder.rglob("*"):
        if not path.is_file():
            continue
        content = path.read_bytes()
        if (
            FORBIDDEN_FILES.search(path.name)
            or TOKEN.search(content)
            or any(text.lower() in content.lower() for text in private)
        ):
            suspects.append(str(path.relative_to(folder)))
    return suspects


def install() -> None:
    """Pone el programa en la carpeta de programas del usuario.

    Tus datos están en otra carpeta: aquí no se tocan.
    """
    target = Path(os.environ["LOCALAPPDATA"]) / "Programs" / NAME
    new = target.with_name(f"{NAME} (nuevo)")
    old = target.with_name(f"{NAME} (antiguo)")
    for leftover in (new, old):  # De una instalación que se quedó a medias.
        shutil.rmtree(leftover, ignore_errors=True)
    shutil.copytree(PROGRAM, new)
    if target.exists():
        try:
            target.rename(old)
        except PermissionError:
            shutil.rmtree(new)
            sys.exit("Cierra Bambu Tracker y vuelve a ejecutar este comando.")
    new.rename(target)
    shutil.rmtree(old, ignore_errors=True)
    create_shortcuts(target / f"{NAME}.exe")
    print(f"Instalado en {target}, con acceso directo en el escritorio.")


def create_shortcuts(program: Path) -> None:
    """Accesos directos en el escritorio y en el menú Inicio."""
    # Windows sabe dónde están esas carpetas, aunque las guarde OneDrive.
    script = """
        $shell = New-Object -ComObject WScript.Shell
        foreach ($folder in 'Desktop', 'Programs') {
            $path = Join-Path ([Environment]::GetFolderPath($folder)) "$env:APP.lnk"
            $link = $shell.CreateShortcut($path)
            $link.TargetPath = $env:TARGET
            $link.WorkingDirectory = Split-Path $env:TARGET
            $link.Save()
        }
    """
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        env=os.environ | {"APP": NAME, "TARGET": str(program)},
        check=True,
    )


def main() -> None:
    build_frontend()
    build_program()
    for instructions in ("LEEME.txt", "README.txt"):  # En español y en inglés.
        shutil.copy(BACKEND / instructions, PROGRAM)
    if suspects := find_private_data(PROGRAM):
        shutil.rmtree(PROGRAM)  # Así no se puede compartir por error.
        sys.exit("Programa descartado: datos personales en " + ", ".join(suspects))
    size = sum(path.stat().st_size for path in PROGRAM.rglob("*") if path.is_file())
    print(f"\nPrograma listo en {PROGRAM} ({size / 1024**2:.0f} MB)")
    # Para compartirlo, con las instrucciones dentro.
    shutil.make_archive(str(PROGRAM), "zip", OUTPUT, NAME)
    if "--install" in sys.argv:
        install()


if __name__ == "__main__":
    main()
