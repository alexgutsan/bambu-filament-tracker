# Bambu Tracker

[Read this in English](README.md)

Aplicación local para Windows que controla el filamento de una impresora Bambu Lab: qué bobinas tienes, cuánto queda en cada una y en qué se ha gastado. Está hecha para la P2S. Se puede usar en español y en inglés.

## Qué hace
- **Biblioteca:** tus bobinas en estanterías, ordenadas por material y color, con lo que queda en cada una.
- **Trabajos:** trae el historial de impresiones de tu cuenta de Bambu Lab o los añade a mano. Propone la bobina que coincide con cada filamento y, al confirmarla, descuenta los gramos. También muestra el coste y la duración, y permite agrupar trabajos.
- **Estadísticas:** filamento gastado, dinero, horas de impresión, colores más usados y qué conviene reponer.
- **Revisiones:** avisa de cuándo toca cada mantenimiento, con sus pasos y la guía oficial.
- **Copias de seguridad:** guarda todos los datos en un archivo y los restaura, también en otro ordenador.

Los datos se quedan en tu ordenador. Para conectar con Bambu Lab se usa un código que llega por correo: nunca se pide la contraseña. El pase de acceso se guarda en el Administrador de credenciales de Windows.

Es un proyecto personal, sin relación con Bambu Lab. El historial se lee de un servicio que Bambu Lab no documenta y que puede dejar de funcionar.

## Descargarlo
Descarga `Bambu.Tracker.zip` de la [última versión](https://github.com/alexgutsan/bambu-filament-tracker/releases/latest), descomprime la carpeta entera y abre `Bambu Tracker.exe`. Necesita Windows 10 u 11 de 64 bits, pero no Python ni Node.js. Dentro va `LEEME.txt`, con las instrucciones completas.

La primera vez usa el idioma de Windows: español si Windows está en español y, si no, inglés. Se cambia al pie de la aplicación.

## Generar el programa
Tras la instalación del apartado siguiente, ejecuta desde `backend/`:

```powershell
.venv\Scripts\python build_program.py --install
```

- Lo instala en `%LOCALAPPDATA%\Programs\Bambu Tracker`, con accesos directos en el escritorio y en el menú Inicio.
- Deja `dist/Bambu Tracker.zip` para compartirlo. Dentro van las instrucciones para quien lo reciba, en español (`LEEME.txt`) y en inglés (`README.txt`).
- Sus datos están en `%LOCALAPPDATA%\Bambu Tracker` y se conservan al actualizar.

Para actualizarlo, ciérralo y ejecuta el mismo comando. Sin `--install`, solo se genera en `dist/`.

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

## Probar los cambios
Haz doble clic en `Abrir Bambu Tracker.bat`: arranca todo y abre el navegador. Para cerrarlo, cierra su ventana.

También se puede arrancar a mano, cada parte en su propia terminal:

```powershell
# Terminal 1, desde backend/ (http://127.0.0.1:8000, documentación en /docs)
.venv\Scripts\python -m uvicorn app.main:app --reload

# Terminal 2, desde frontend/ (http://localhost:3000)
npm run dev
```

Así se usan otros datos, los de `backend/data/bambu-tracker.db`, y las pruebas no tocan el inventario del programa. Para probar con datos reales, guarda una copia en el programa y restáurala aquí. El acceso a Bambu Lab sí es el mismo en los dos.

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
- Decisiones técnicas y mapa del código: `Arquitectura.md`
- Reglas de arquitectura: `.claude/rules/architecture.md`
- Contexto para agentes: `CLAUDE.md`
- Instrucciones que acompañan al programa: `backend/LEEME.txt` y, en inglés, `backend/README.txt`
