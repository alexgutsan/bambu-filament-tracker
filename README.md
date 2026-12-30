# Bambu Tracker

Monitor de inventario y consumo de filamento para impresoras Bambu Lab (MVP centrado en P2S, preparado para multi-impresora).

## El programa
Para usar la aplicación basta con el programa de Windows: no necesita Python ni Node.js. Se genera con esto, desde `backend/`:

```powershell
.venv\Scripts\python build_program.py --install
```

Lo instala con un acceso directo en el escritorio y deja `dist/Bambu Tracker.zip` para compartirlo. Guarda sus datos en `%LOCALAPPDATA%\Bambu Tracker`.

Lo que sigue es para cambiar el código.

## Instalación
Requiere Python 3.13 y Node.js 22.12 o superior. Solo hace falta la primera vez:

```powershell
cd backend
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt

cd ..\frontend
npm install

# Activa la protección que rechaza commits con credenciales
git config core.hooksPath .githooks
```

## Arrancar
Haz doble clic en `Abrir Bambu Tracker.bat`: arranca todo y abre el navegador. Para cerrarlo, cierra su ventana.

También se puede arrancar a mano. Hay dos programas: cada uno se arranca en su propia terminal.

```powershell
# Terminal 1, desde backend/ (http://127.0.0.1:8000, documentación en /docs)
.venv\Scripts\python -m uvicorn app.main:app --reload

# Terminal 2, desde frontend/ (http://localhost:3000)
npm run dev
```

Al desarrollar, los datos se guardan en `backend/data/bambu-tracker.db`, que se crea al arrancar. Para hacer una copia de seguridad, pulsa "Guardar una copia" al pie de la aplicación; con "Restaurar una copia" se recupera.

## Comprobar el código
```powershell
# Desde backend/
.venv\Scripts\python -m pytest          # tests
.venv\Scripts\python -m ruff check .    # detectar errores
.venv\Scripts\python -m ruff format .   # dar formato

# Desde frontend/
npm run lint          # detectar errores
npm run typecheck     # comprobar tipos
npm run format        # dar formato
npm run build         # compilar para producción
```

## Documentación
- Qué está hecho y qué falta: `docs/ESTADO.md`
- Especificación funcional: `docs/SPEC.md`
- Contexto para agentes: `CLAUDE.md`
- Reglas de arquitectura: `.claude/rules/architecture.md`
- Decisiones técnicas y trade-offs: `Arquitectura.md`
