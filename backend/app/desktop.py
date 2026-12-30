"""Arranca Bambu Tracker como un programa normal, con su propia ventana.

    python -m app.desktop

La ventana usa WebView2, el motor de Edge que ya trae Windows. Dentro muestra la
misma interfaz de siempre, que sirve FastAPI desde un hilo de este programa. Al
cerrar la ventana se para todo.
"""

import ctypes
import socket
import time
from ctypes import wintypes
from threading import Thread

import uvicorn
import webview
from alembic.util import CommandError

from app.db.backup import open_database
from app.db.database import database_path
from app.language import load_language, t
from app.main import app

TITLE = "Bambu Tracker"

ALREADY_EXISTS = 183  # Código de Windows: ese nombre ya está en uso.
RESTORE_WINDOW = 9
ERROR_ICON = 0x10

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateMutexW.restype = wintypes.HANDLE
user32 = ctypes.WinDLL("user32")
user32.FindWindowW.restype = wintypes.HWND
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]


class Server:
    """FastAPI funcionando en un hilo de este mismo programa."""

    def __init__(self) -> None:
        # Puerto 0: Windows elige uno libre, así no choca con otros programas.
        # 127.0.0.1 solo atiende a este ordenador.
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        self.url = f"http://127.0.0.1:{listener.getsockname()[1]}"
        # Sin registro: el programa no tiene una consola donde escribirlo.
        self._server = uvicorn.Server(uvicorn.Config(app, log_config=None))
        self._thread = Thread(
            target=self._server.run, kwargs={"sockets": [listener]}, daemon=True
        )

    def start(self) -> None:
        """Arranca y espera a que esté listo para responder."""
        self._thread.start()
        while not self._server.started:
            if not self._thread.is_alive():
                raise RuntimeError("El servidor no ha arrancado.")
            time.sleep(0.02)

    def stop(self) -> None:
        """Deja terminar lo que esté a medias y lo cierra."""
        self._server.should_exit = True
        self._thread.join(timeout=5)


def is_first(name: str = "Local\\BambuTracker") -> bool:
    """Reserva un nombre en Windows. Si ya está reservado, hay otra abierta.

    Windows lo libera solo cuando el programa termina, aunque sea de golpe.
    """
    kernel32.CreateMutexW(None, False, name)
    return ctypes.get_last_error() != ALREADY_EXISTS


def show_open_window() -> None:
    """Trae al frente la ventana que ya estaba abierta."""
    if window := user32.FindWindowW(None, TITLE):
        user32.ShowWindow(window, RESTORE_WINDOW)
        user32.SetForegroundWindow(window)


def show_error(message: str) -> None:
    user32.MessageBoxW(None, message, TITLE, ERROR_ICON)


def check_renderer(renderer: str) -> bool:
    """Sin WebView2 se usaría Internet Explorer, que no entiende la interfaz."""
    if renderer == "edgechromium":
        return True
    show_error(
        t(
            "Falta Microsoft Edge WebView2, que Windows 11 ya incluye. Descárgalo "
            "gratis de la web de Microsoft, instálalo y vuelve a abrir Bambu Tracker.",
            "Microsoft Edge WebView2 is missing. Windows 11 already includes it. "
            "Download it for free from Microsoft, install it and open Bambu Tracker "
            "again.",
        )
    )
    return False


def main() -> None:
    if not is_first():
        show_open_window()
        return

    # Se abren los datos antes que la ventana, para explicar bien qué ha fallado.
    try:
        load_language(database_path().parent)
        open_database(database_path())
        server = Server()
        server.start()
    except CommandError:
        # Alembic no conoce la última migración de la base de datos.
        show_error(
            t(
                "Tus datos son de una versión más nueva de Bambu Tracker. Abre la "
                "última versión que tengas.",
                "Your data is from a newer version of Bambu Tracker. Open the latest "
                "version you have.",
            )
        )
        return
    except Exception as error:
        show_error(
            t("Bambu Tracker no ha podido arrancar", "Bambu Tracker could not start")
            + f" ({type(error).__name__}).\n\n"
            + t("Tus datos están en:", "Your data is in:")
            + f"\n{database_path()}"
        )
        return

    webview.settings["ALLOW_DOWNLOADS"] = True  # Pregunta dónde guardar la copia.
    webview.settings["ALLOW_FILE_URLS"] = False
    window = webview.create_window(
        TITLE,
        server.url,
        width=1280,
        height=860,
        min_size=(420, 600),
        background_color="#F7F2EA",  # Mientras carga, el fondo de la interfaz.
        text_select=True,
    )
    window.events.initialized += check_renderer
    # Espera aquí hasta que se cierra la ventana.
    all_files = t("Todos los archivos", "All files")
    webview.start(localization={"windows.fileFilter.allFiles": all_files})
    server.stop()


if __name__ == "__main__":
    main()
