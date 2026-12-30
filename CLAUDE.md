# Bambu Tracker

## Qué es
Aplicación local para una Bambu Lab P2S (datos preparados para varias impresoras): inventario de bobinas, descuento auditable a partir del historial de impresiones, estadísticas y recordatorios de mantenimiento. Está terminada y se usa como programa de Windows.

La especificación completa está en `docs/SPEC.md`: consúltala antes de planificar una funcionalidad.

Qué está hecho y cuál es el siguiente paso: `docs/ESTADO.md`. Actualízalo al cerrar cada paso.

## Stack
- `backend/`: Python 3.13 + FastAPI; SQLite + SQLAlchemy + Alembic
- `frontend/`: React + Vite + TypeScript + Tailwind CSS + Motion
- Calidad: pytest y Ruff en Python; oxlint, Prettier y `tsc` en la interfaz
- Se empaqueta todo en un único programa de Windows con PyInstaller y pywebview. Las dependencias de la aplicación van en `requirements.txt` y las de desarrollo en `requirements-dev.txt`
- Las reglas de negocio van solo en Python: la interfaz muestra datos y envía formularios
- La aplicación está en español e inglés: todo texto visible se escribe con `t("español", "inglés")`, en Python (`app/language.py`) y en la interfaz (`language.ts`). El código, los comentarios y los documentos técnicos van en español

## Datos
- **Programa instalado:** `%LOCALAPPDATA%\Bambu Tracker`. Es el inventario bueno: no abrirlo ni cambiarlo para hacer pruebas.
- **Desarrollo:** `backend/data/bambu-tracker.db`, fuera de Git.
- **Otra ubicación, por ejemplo para pruebas:** variable de entorno `BAMBU_TRACKER_DB`.
- El acceso a Bambu Lab está en el Administrador de credenciales de Windows y lo comparten el programa y el desarrollo.

## Comandos
Para desarrollar se arrancan dos procesos, cada uno en su propia terminal.

```powershell
# Terminal 1, desde backend/ (http://127.0.0.1:8000, documentación en /docs)
.venv\Scripts\python -m uvicorn app.main:app --reload

# Terminal 2, desde frontend/ (http://localhost:3000)
npm run dev
```

```powershell
# Desde backend/
.venv\Scripts\python -m pytest          # tests
.venv\Scripts\python -m ruff check .    # detectar errores
.venv\Scripts\python -m ruff format .   # dar formato
.venv\Scripts\python -m app.desktop     # abrir la ventana del programa sin empaquetar (antes, npm run build)
.venv\Scripts\python build_program.py --install   # generar el programa de Windows e instalarlo (antes, cerrarlo)
.venv\Scripts\python -m alembic revision --autogenerate -m "Descripción"   # nueva migración tras cambiar models.py

# Desde frontend/
npm run lint          # detectar errores
npm run typecheck     # comprobar tipos
npm run format        # dar formato
npm run build         # compilar para producción
```

## Reglas de oro
- Todo descuento de stock pasa por `stock_ledger` (nunca restar `remaining_grams` directo).
- Los gramos solo cambian mediante las funciones de `backend/app/db/ledger.py`, dentro de una transacción.
- Ingesta idempotente: `(printer_id, external_job_id)` es único en la tabla de trabajos.
- Un solo dato de gramos por filamento (`grams`), con la purga incluida. No separarla ni mostrarla.
- Los tests nunca usan la cuenta de Bambu Lab ni las credenciales reales: nube simulada y almacén en memoria.
- No guardar secretos ni credenciales en logs o código.
- **Cuenta de Bambu Lab:** el correo, la contraseña, los códigos y el pase de acceso nunca se escriben en el repositorio, los commits, los tests, los logs, la base de datos ni el programa empaquetado. No pedirlos en el chat ni pedir la contraseña: se entra con el código del correo.
- `.githooks/pre-commit` rechaza commits con credenciales. No saltárselo con `--no-verify`. En una copia nueva se activa con `git config core.hooksPath .githooks`.

## Flujo de trabajo
- Explorar -> Planificar -> Implementar -> Verificar.
- Antes de dar por cerrado un cambio de código, usar la skill `verify-change`.
- Un cambio de código no llega al programa instalado hasta volver a generarlo con `build_program.py --install`.
- Al tomar o cambiar una decisión técnica, registrarla en `Arquitectura.md`: para qué sirve, por qué, alternativas y trade-offs.
- Si cambia `README.md` (inglés) o `backend/README.txt`, cambiar también `README.es.md` o `backend/LEEME.txt`, y al revés.
- No modificar migraciones ya aplicadas; crear una nueva. Se aplican solas al arrancar, también a los datos del programa.

## Forma de trabajar conmigo
- Es mi primer proyecto con Claude Code: explica qué se va a hacer, por qué y qué archivos se tocan.
- Me manejo con Python y quiero entender el código. TypeScript y React requieren más explicación.
- Avanza por pasos y espera mi OK antes de pasar al siguiente o de tomar una decisión técnica.
- Código simple y directo, sin capas innecesarias.
- Comentarios claros en español que expliquen qué hace cada bloque y por qué.
