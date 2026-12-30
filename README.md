# Bambu Tracker

[Léelo en español](README.es.md)

A local Windows app that keeps track of the filament for a Bambu Lab printer: which spools you have, how much is left on each one and what it was used for. Made for the P2S. The app is available in English and Spanish.

## What it does
- **Library:** your spools on shelves, sorted by material and color, with what is left on each one.
- **Jobs:** imports the print history from your Bambu Lab account, or lets you add jobs by hand. It suggests the spool that matches each filament and deducts the grams when you confirm. It also shows cost and duration, and lets you group jobs.
- **Statistics:** filament used, money, print hours, most used colors and what to restock.
- **Maintenance:** tells you when each task is due, with its steps and the official guide.
- **Backups:** saves all your data to one file and restores it, on another computer too.

Your data stays on your computer. To connect to Bambu Lab, the app uses a code sent to your email: it never asks for your password. The access token is kept in Windows Credential Manager.

This is a personal project, not affiliated with Bambu Lab. The history is read from a service that Bambu Lab does not document and that may stop working.

## Download
Get `Bambu.Tracker.zip` from the [latest release](https://github.com/alexgutsan/bambu-filament-tracker/releases/latest), extract the whole folder and open `Bambu Tracker.exe`. It needs 64-bit Windows 10 or 11, but not Python or Node.js. `README.txt`, inside the folder, has the full instructions.

The first time, the app uses the language of Windows: Spanish if Windows is in Spanish, English otherwise. You can change it at the bottom of the app.

The rest of this page is for working on the code. The code comments and the technical documents are in Spanish.

## Setup
Requires Python 3.13 and Node.js 22.12 or later. Only needed once:

```powershell
cd backend
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt

cd ..\frontend
npm install

# Turns on the check that rejects commits containing credentials
git config core.hooksPath .githooks
```

## Trying your changes
Double-click `Abrir Bambu Tracker.bat`: it starts everything and opens the browser. Close its window to stop it.

You can also start each part by hand, in its own terminal:

```powershell
# Terminal 1, from backend/ (http://127.0.0.1:8000, API docs at /docs)
.venv\Scripts\python -m uvicorn app.main:app --reload

# Terminal 2, from frontend/ (http://localhost:3000)
npm run dev
```

This uses separate data, in `backend/data/bambu-tracker.db`, so your tests do not touch the inventory of the installed program. The Bambu Lab access is shared by both.

## Building the program
From `backend/`:

```powershell
.venv\Scripts\python build_program.py --install
```

- It installs the program in `%LOCALAPPDATA%\Programs\Bambu Tracker`, with shortcuts on the desktop and in the Start menu.
- It creates `dist/Bambu Tracker.zip`, ready to share, with instructions in both languages.
- Your data is in `%LOCALAPPDATA%\Bambu Tracker` and is kept when you update.

To update, close the program and run the same command. Without `--install`, it only builds it in `dist/`.

## Checking the code
```powershell
# From backend/
.venv\Scripts\python -m pytest          # tests
.venv\Scripts\python -m ruff check .    # find errors
.venv\Scripts\python -m ruff format .   # format

# From frontend/
npm run lint          # find errors
npm run typecheck     # check types
npm run format        # format
npm run build         # production build
```

## Documentation
In Spanish:
- What is done and what is left: `docs/ESTADO.md`
- Functional specification: `docs/SPEC.md`
- Technical decisions and code map: `Arquitectura.md`
