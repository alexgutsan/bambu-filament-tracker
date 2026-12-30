# Arquitectura y decisiones

Qué usa Bambu Tracker, para qué sirve cada pieza, por qué se eligió y a qué renunciamos con cada elección (*trade-off*).

- **Qué debe hacer la aplicación:** `docs/SPEC.md`
- **Cómo se organiza el código:** `.claude/rules/architecture.md`
- **Por qué está hecho así:** este documento
- **Qué está hecho y qué falta:** `docs/ESTADO.md`

Estados: **Aplicada** (ya está en el proyecto) · **Acordada** (decidida, pendiente de construir) · **Sustituida** (ya no se usa; se conserva para recordar el motivo).

## Cómo encajan las piezas

**El programa de Windows** es un solo proceso:

```text
Bambu Tracker.exe
  ventana (WebView2) ──> FastAPI (puerto libre) ──> SQLite, en %LOCALAPPDATA%\Bambu Tracker
  muestra la interfaz    sirve la interfaz y        guarda los datos
                         aplica las reglas
```

**Al desarrollar** hay dos, para ver los cambios de la interfaz al momento:

```text
Navegador ──> Vite (React, puerto 3000) ──/api──> FastAPI (puerto 8000) ──> SQLite, en backend/data
```

En los dos casos, FastAPI es el único que habla con la nube de Bambu Lab y con el Administrador de credenciales de Windows, donde está el pase de acceso.

## Tablas

```text
printers ──< print_jobs ──< job_usages >── spools
                  │                          │
                  └──────< stock_ledger >────┘

printers ──< maintenance_done
job_groups ──< print_jobs
```

`──<` significa «uno tiene varios»: una impresora tiene varios trabajos.

| Tabla | Qué guarda |
|---|---|
| `printers` | Impresoras: nombre, modelo y primer día con ella |
| `spools` | Bobinas y sus gramos restantes |
| `print_jobs` | Trabajos, cuántas veces se imprimieron y si están pendientes, descontados, revertidos o ya contados |
| `job_groups` | Nombre de cada grupo de trabajos. Cada trabajo guarda a cuál pertenece |
| `job_usages` | Gramos y color de cada filamento de un trabajo |
| `stock_ledger` | Movimientos de cada bobina |
| `maintenance_done` | Días en que se hizo cada revisión de una impresora |

## Mapa del proyecto

### Raíz

| Archivo o carpeta | Para qué sirve |
|---|---|
| `Abrir Bambu Tracker.bat` | Arranca la aplicación con doble clic, sin escribir comandos |
| `Arquitectura.md` | Este documento |
| `CLAUDE.md` | Instrucciones para Claude Code |
| `.claude/` | Reglas, revisor y verificación que usa Claude Code |
| `docs/` | Especificación y estado del proyecto |
| `.githooks/pre-commit` | Rechaza commits que parezcan llevar credenciales |
| `dist/` | Programa generado; no se sube a Git |

### Python: arranque y programa

| Archivo o carpeta | Para qué sirve |
|---|---|
| `backend/app/main.py` | Arranque del servidor: reúne las rutas y rechaza las peticiones de otras webs |
| `backend/app/frontend.py` | Sirve la interfaz compilada |
| `backend/app/desktop.py` | Arranca la aplicación como programa, con su ventana |
| `backend/build_program.py` | Genera el programa de Windows |
| `backend/icon.ico` | Icono del programa |
| `backend/LEEME.txt`, `backend/README.txt` | Instrucciones que acompañan al programa, en español y en inglés |
| `backend/requirements.txt` | Dependencias de la aplicación |
| `backend/requirements-dev.txt` | Lo anterior más las herramientas de desarrollo |
| `backend/pyproject.toml` | Configuración de pytest y Ruff |
| `backend/tests/` | Tests |
| `backend/data/` | Tus datos; no se suben a Git |
| `backend/.venv/` | Entorno virtual con las dependencias instaladas; no se sube a Git |

### Python: rutas

| Archivo o carpeta | Para qué sirve |
|---|---|
| `backend/app/api/` | Rutas: validan lo que llega y llaman a las reglas |
| `backend/app/api/dependencies.py` | Piezas comunes: la transacción de cada petición y los tipos de datos |
| `backend/app/api/printers.py` | Datos de la impresora |
| `backend/app/api/spools.py` | Bobinas y su historial |
| `backend/app/api/jobs.py` | Trabajos: traerlos, añadirlos, descontarlos, ajustarlos y eliminarlos |
| `backend/app/api/groups.py` | Agrupa trabajos y suma sus gramos, coste y tiempo |
| `backend/app/api/summary.py` | Calcula el resumen (lo que queda y lo gastado), el ranking de colores y qué reponer |
| `backend/app/api/maintenance.py` | Calcula cuándo toca cada revisión y apunta las hechas |
| `backend/app/api/bambu.py` | Rutas para conectar y desconectar la cuenta |
| `backend/app/api/backup.py` | Rutas para guardar y restaurar una copia |
| `backend/app/api/language.py` | Rutas para saber y cambiar el idioma |
| `backend/app/language.py` | Idioma actual y `t(español, inglés)`, que elige cada texto |

### Python: reglas, datos y conexión

| Archivo o carpeta | Para qué sirve |
|---|---|
| `backend/app/domain/consumption.py` | Reglas de consumo en Python puro |
| `backend/app/domain/colors.py` | Nombres de los colores y cuándo dos son el mismo |
| `backend/app/domain/maintenance.py` | Revisiones de la impresora: plazos, pasos y enlaces oficiales |
| `backend/app/db/ledger.py` | Alta, descuento, ajuste, corrección y reversión: lo único que cambia el stock |
| `backend/app/db/models.py` | Definición de las tablas |
| `backend/app/db/database.py` | Conexión con SQLite y aplicación de migraciones |
| `backend/app/db/types.py` | Conversión de decimales y fechas para SQLite |
| `backend/app/db/costs.py` | Calcula lo que cuesta el filamento de cada trabajo |
| `backend/app/db/backup.py` | Guarda y restaura copias de la base de datos |
| `backend/app/db/migrations/` | Historial de cambios de las tablas |
| `backend/app/connectors/bambu_cloud.py` | Entra en Bambu Lab con el código del correo y descarga el historial |
| `backend/app/connectors/token_store.py` | Guarda el pase de acceso en Windows |

### Interfaz: base

| Archivo o carpeta | Para qué sirve |
|---|---|
| `frontend/index.html` | Página HTML donde se carga React |
| `frontend/src/main.tsx` | Punto de entrada de la interfaz |
| `frontend/src/app.tsx` | Carga los datos y muestra la cabecera y la vista elegida |
| `frontend/src/view.ts` | Lista de vistas y cuál está abierta |
| `frontend/src/api.ts` | Único archivo que habla con Python |
| `frontend/src/language.ts` | Idioma de la interfaz y `t(español, inglés)` |
| `frontend/src/format.ts` | Formato de gramos, precios y fechas en el idioma elegido |
| `frontend/src/color.ts` | Orden de las bobinas por color |
| `frontend/src/styles.ts` | Estilo común de botones, tarjetas y títulos |
| `frontend/src/index.css` | Colores del tema claro y oscuro, y medidas de los muebles |
| `frontend/public/impresoras/` | Imagen de cada modelo de impresora |
| `frontend/package.json` | Dependencias y comandos de la interfaz |
| `frontend/package-lock.json` | Versiones exactas instaladas; lo genera npm |
| `frontend/vite.config.ts` | Configuración de Vite; envía `/api` a Python |
| `frontend/tsconfig.json` | Configuración de TypeScript |
| `frontend/.oxlintrc.json` | Reglas de detección de errores |

### Interfaz: Biblioteca
En `frontend/src/components/`:

| Archivo o carpeta | Para qué sirve |
|---|---|
| `library.tsx` | Biblioteca: agrupa las bobinas por material y abre la ficha de la elegida |
| `shelf.tsx` | Mueble de un material, con sus baldas y bobinas |
| `spool-3d.tsx` | Dibujo en 3D de una bobina |
| `spool-details.tsx` | Ficha de una bobina, con sus datos y acciones |
| `spool-form.tsx` | Añade o edita una bobina |
| `correction-form.tsx` | Corrige lo que queda en una bobina |
| `delete-spool-form.tsx` | Confirma que se elimina una bobina |
| `history-dialog.tsx` | Movimientos de una bobina |

### Interfaz: Trabajos
En `frontend/src/components/`:

| Archivo o carpeta | Para qué sirve |
|---|---|
| `jobs-section.tsx` | Vista Trabajos: la lista y los botones para traerlos o añadirlos |
| `expandable-row.tsx` | Fila que se despliega, común a trabajos y grupos |
| `job-row.tsx` | Un trabajo, con su detalle y sus acciones |
| `group-row.tsx` | Un grupo, con sus totales y sus trabajos |
| `group-form.tsx` | Crea o edita un grupo |
| `manual-job-form.tsx` | Añade un trabajo a mano |
| `apply-form.tsx` | Elige las bobinas de un trabajo y lo descuenta |
| `adjust-form.tsx` | Corrige los gramos de un trabajo ya descontado |
| `times-form.tsx` | Indica cuántas veces se imprimió un trabajo |
| `delete-job-form.tsx` | Confirma que se elimina un trabajo |
| `spool-select.tsx` | Lista desplegable para elegir una bobina |
| `connect-dialog.tsx` | Conecta la cuenta de Bambu Lab: correo y código |

### Interfaz: Estadísticas y Revisiones
En `frontend/src/components/`:

| Archivo o carpeta | Para qué sirve |
|---|---|
| `summary-panel.tsx` | Resumen: lo que queda y lo gastado |
| `color-ranking.tsx` | Rankings de los colores más usados y más gastados |
| `restock-list.tsx` | Lista de colores que conviene pedir |
| `maintenance-section.tsx` | Vista Revisiones |
| `task-card.tsx` | Tarjeta de una revisión |
| `guide-link.tsx` | Enlace a la wiki de Bambu Lab |

### Interfaz: piezas comunes
En `frontend/src/components/`:

| Archivo o carpeta | Para qué sirve |
|---|---|
| `navigation.tsx` | Enlaces a las vistas |
| `printer-button.tsx` | Impresora de la cabecera y ventana con sus datos |
| `backup-bar.tsx` | Pie de página: guardar y restaurar una copia, y el idioma |
| `language-switch.tsx` | Selector de idioma, con el actual en oscuro |
| `dialog.tsx` | Ventana común |
| `form-dialog.tsx` | Ventana con formulario: guarda, espera y muestra errores |
| `field.tsx` | Campo de formulario con su etiqueta |
| `color-dot.tsx` | Muestra redonda de un color |
| `animated-grams.tsx` | Gramos que cuentan hasta su nuevo valor |
| `icon.tsx` | Iconos |

## Herramientas

| Herramienta | Para qué sirve | Estado |
|---|---|---|
| FastAPI | Crear las rutas del servidor y validar los datos | Aplicada |
| Uvicorn | Programa que ejecuta FastAPI | Aplicada |
| pytest | Tests | Aplicada |
| HTTPX2 | Hablar con Bambu Lab y probar las rutas | Aplicada |
| keyring | Guardar el pase de acceso en el Administrador de credenciales de Windows | Aplicada |
| Ruff | Errores y formato de Python | Aplicada |
| pywebview | Mostrar la aplicación en su propia ventana | Aplicada |
| PyInstaller | Reunir Python, las librerías y la interfaz en un programa de Windows | Aplicada |
| React | Construir la interfaz con componentes | Aplicada |
| Vite | Servir y compilar la interfaz | Aplicada |
| TypeScript | Detectar errores de tipos en la interfaz | Aplicada |
| Tailwind CSS | Estilos | Aplicada |
| Motion | Animaciones | Aplicada |
| oxlint | Detectar errores en la interfaz | Aplicada |
| Prettier | Formato de la interfaz | Aplicada |
| SQLite | Guardar los datos | Aplicada |
| SQLAlchemy | Tablas y consultas desde Python | Aplicada |
| Alembic | Migraciones: cambios versionados de las tablas | Aplicada |

## Decisiones

### 1. Next.js para interfaz y servidor
**Sustituida por la decisión 15 · 2026-12-29**

- **Por qué:** un solo proyecto, un lenguaje y un comando para arrancarlo todo.
- **Alternativa:** React con Vite y un servidor aparte. Cada pieza es más simple, pero hay que coordinar dos.
- **Trade-off:** Next.js tiene más conceptos que aprender, como qué se ejecuta en el servidor y qué en el navegador.

### 2. TypeScript en lugar de JavaScript para la interfaz
**Aplicada · 2026-12-29**

- **Por qué:** detecta errores como confundir un texto con un número de gramos.
- **Alternativa:** JavaScript, con menos que escribir y menos protección.
- **Trade-off:** hay que declarar la forma de los datos.

### 3. Tailwind CSS para los estilos
**Aplicada · 2026-12-29**

- **Por qué:** el estilo se lee junto al componente. Los colores tienen nombre (`fondo`, `acento`) y se cambian en un único archivo.
- **Alternativas:** CSS tradicional, o una librería de componentes ya hechos, más rápida pero con menos control visual.
- **Trade-off:** las listas de clases pueden ser largas.

### 4. Motion para las animaciones
**Aplicada · 2026-12-29**

- **Por qué:** facilita animar datos, como el nivel de una bobina. Es el nombre actual de Framer Motion: se instala como `motion`.
- **Alternativa:** animaciones CSS, sin dependencias, pero más laboriosas al coordinar cambios.
- **Trade-off:** añade código al navegador. Se respeta la opción del sistema de reducir el movimiento.

### 5. Fuentes del sistema
**Sustituida por la decisión 36 · 2026-12-29**

- **Por qué:** no hay que descargar nada y el proyecto se compila sin conexión.
- **Alternativa:** Google Fonts, con más personalidad, pero con una descarga al compilar.
- **Trade-off:** el texto se ve algo distinto en cada sistema operativo.

### 6. ESLint 9 y no la última versión
**Sustituida por la decisión 16 · 2026-12-29**

- **Por qué:** tres plugins que usa la configuración de Next.js solo declaran compatibilidad hasta la 9.
- **Alternativa:** ESLint 10. Funcionó al probarla, pero con avisos de incompatibilidad al instalar.
- **Trade-off:** habrá que actualizar cuando los plugins la admitan.

### 7. SQLite como base de datos
**Aplicada · 2026-12-29**

- **Por qué:** es un archivo local, suficiente para una persona y fácil de copiar como respaldo.
- **Alternativa:** PostgreSQL, mejor con muchos usuarios a la vez, pero exige mantener un servidor.
- **Trade-off:** no es la opción adecuada si algún día se convierte en un servicio en la nube multiusuario.

### 8. Drizzle ORM para acceder a los datos
**Sustituida por la decisión 17 antes de instalarse · 2026-12-29**

- **Por qué:** las tablas se definen en TypeScript, con consultas parecidas a SQL y migraciones versionadas.
- **Alternativas:** SQL directo, sin dependencias pero con menos ayuda de tipos; o Prisma, más completo pero con más herramientas propias.
- **Trade-off:** conviene entender algo de SQL.

### 9. Libro de movimientos para el stock
**Aplicada · 2026-12-29**

- **Por qué:** cada gasto, ajuste o reversión añade una línea a `stock_ledger`, así que siempre se sabe por qué cambió una bobina. `remaining_grams` se actualiza en la misma transacción: se guardan ambos cambios o ninguno.
- **Alternativas:** cambiar solo el número de gramos, más simple pero sin historial; o calcular siempre el restante sumando movimientos, sin dato repetido pero con consultas más complejas.
- **Trade-off:** el restante queda guardado en dos formas, y los tests deben comprobar que coinciden.

### 10. Evitar duplicados en la tabla de trabajos
**Aplicada · 2026-12-29**

- **Por qué:** `(printer_id, external_job_id)` identifica un trabajo. Un trabajo con dos colores genera dos movimientos, por lo que la clave no puede ser única en `stock_ledger`.
- **Alternativa:** detectar duplicados por nombre y fecha, menos fiable porque se puede repetir una impresión.
- **Trade-off:** cada importador debe aportar un identificador estable.

### 11. Tres tipos de gramos
**Sustituida por la 44 · 2026-12-29**

- **Impresión:** la pieza, incluidos los soportes.
- **Purga:** lo expulsado al cambiar de filamento, incluida la torre de purga.
- **Desecho:** cualquier otra pérdida, como los restos de una impresión fallida.
- **Por qué:** permite ver en qué se va el filamento y no solo cuánto se gasta.
- **Alternativa:** un único total, más simple pero sin ese desglose.
- **Trade-off:** la impresora quizá no dé los tres datos por separado; algunos podrían ser estimados o manuales.

### 12. Confirmar la bobina antes de descontar
**Aplicada · 2026-12-29**

- **Por qué:** el historial puede indicar «PLA negro», pero no cuál de dos bobinas negras se usó.
- **Ayuda:** si solo hay una bobina con ese material y color, aparece ya elegida, pero hay que confirmarla.
- **Alternativa:** elegirla automáticamente, más cómodo pero con riesgo de descontar de la equivocada.
- **Trade-off:** requiere un paso manual por trabajo.

### 13. Historial de prueba antes que la impresora real
**Sustituida por la 45, ya con el historial real · 2026-12-29**

- **Por qué:** permite construir y probar el descuento sin depender de la red ni del firmware. La lectura queda aislada en `backend/app/connectors/`.
- **Alternativa:** empezar por la P2S, para descubrir antes sus límites, pero bloqueando el resto si falla.
- **Trade-off:** no se sabía qué datos daba realmente Bambu Lab hasta conectar con la nube.

### 14. Aplicación accesible solo desde este ordenador
**Aplicada · 2026-12-29**

- **Por qué:** la aplicación no tiene usuarios ni contraseña. El programa, Uvicorn y Vite escuchan solo en este ordenador.
- **Alternativa:** abrirla a la red para verla desde el móvil, pero cualquiera en ella podría cambiar el stock.
- **Trade-off:** no se puede usar desde otros dispositivos.

### 15. Python para la lógica y React para la interfaz
**Aplicada · 2026-12-29**

- **Por qué:** quien mantiene el proyecto se maneja con Python y quiere entender el código. Así, las reglas de stock y la conexión con la impresora están en ese lenguaje. FastAPI además valida los datos y genera una página para probar las rutas (`/docs`).
- **Alternativas:** seguir solo con TypeScript, un único proyecto pero en un lenguaje menos conocido; Django o Flask con HTML, donde cuesta más animar la interfaz; o Streamlit, muy rápido pero con poco control visual.
- **Trade-off:** hay dos lenguajes y, al desarrollar, dos programas en marcha.

### 16. Vite, oxlint y TypeScript 7
**Aplicada · 2026-12-29**

- **Por qué:** es la combinación de la plantilla oficial de Vite. Next.js ya no aporta nada, porque el servidor es Python.
- **Alternativa:** ESLint, con más reglas y plugins, pero más configuración y sin soporte para TypeScript 7 en `typescript-eslint`.
- **Trade-off:** oxlint tiene menos plugins disponibles.

### 17. SQLAlchemy y Alembic para los datos
**Aplicada · 2026-12-29**

- **Por qué:** las tablas se definen como clases de Python y los cambios quedan versionados. Son herramientas muy usadas y documentadas.
- **Alternativas:** el módulo `sqlite3` de Python, sin dependencias pero con más SQL manual y migraciones propias; o SQLModel, más breve pero con otra capa por encima de SQLAlchemy.
- **Trade-off:** SQLAlchemy tiene conceptos propios que aprender, como la sesión.

### 18. Entorno virtual y `requirements.txt`
**Aplicada · 2026-12-29**

- **Por qué:** `.venv` aísla el proyecto del resto de Python del ordenador, con herramientas que ya incluye Python.
- **Alternativas:** Conda, pensado sobre todo para ciencia de datos; o uv, más rápido pero otra herramienta que instalar.
- **Trade-off:** se fijan las versiones de las dependencias directas, pero no las de las que ellas instalan.

### 19. Un único programa
**Aplicada · 2026-12-30**

- **Por qué:** para usar la aplicación no debería hacer falta abrir dos terminales ni instalar Python o Node.js.
- **Cómo:** al compilar, la interfaz se convierte en archivos normales que FastAPI puede servir, así que queda un solo proceso. Después, PyInstaller lo reúne en un programa de Windows.
- **Hecho, paso 1:** `app/frontend.py` sirve la interfaz compilada en `http://127.0.0.1:8000`. Añade cabeceras que impiden cargar archivos de fuera o mostrar la aplicación dentro de otra web. Para desarrollar se sigue usando Vite.
- **Hecho, paso 2:** el programa guarda sus datos en `%LOCALAPPDATA%\Bambu Tracker`; el desarrollo sigue en `backend/data`, para no tocar el inventario bueno. Antes de cada migración se guarda una copia `antes-de-actualizar-….db`.
- **Hecho, paso 3:** `app/desktop.py` abre la aplicación en su propia ventana con `pywebview`, que usa el motor de Edge incluido en Windows. Al cerrarla se para todo. Usa un puerto libre, solo se abre una vez y explica el motivo si no puede arrancar.
- **Por qué una ventana y no el navegador:** cerrar una pestaña no pararía el programa. A cambio, es una dependencia más.
- **Hecho, paso 4:** `backend/build_program.py` compila la interfaz y genera `dist/Bambu Tracker` con PyInstaller. Si encuentra bases de datos, pases, los correos configurados en Git o rutas del ordenador, descarta el programa.
- **Hecho, paso 5:** con `--install` se instala en `%LOCALAPPDATA%\Programs`, que no pide permisos de administrador, con accesos directos. También deja `dist/Bambu Tracker.zip`, con instrucciones, para compartirlo.
- **Una carpeta y no un solo `.exe`:** arranca más rápido, porque no se descomprime cada vez, y suele dar menos falsas alarmas del antivirus.
- **Ya preparado:** las dependencias de desarrollo están separadas, la aplicación crea sus tablas al arrancar y `BAMBU_TRACKER_DB` permite cambiar dónde se guardan los datos.
- **Alternativas:** Docker, útil para un servidor, pero obliga a instalarlo en cada ordenador y no llega al almacén de credenciales de Windows; o Electron y Tauri, que seguirían necesitando Python.
- **Trade-off:** ocupa bastante más que el código, y Windows puede mostrar un aviso al abrirlo, porque no está firmado. Cada cambio obliga a generarlo de nuevo.

### 20. Decimales exactos
**Aplicada · 2026-12-29**

- **Por qué:** `float` comete pequeños errores (`0.1 + 0.2` no es `0.3`) que se acumularían en el historial. En Python se usa `Decimal`, y en SQLite, enteros en centésimas: 12.34 g se guarda como 1234.
- **Alternativa:** guardar `float` y redondear al mostrar, más simple pero sin garantía de que las sumas cuadren.
- **Trade-off:** al abrir la base de datos con otra herramienta, gramos y precios aparecen multiplicados por 100.

### 21. Movimientos que no se pueden cambiar
**Aplicada · 2026-12-29**

- **Por qué:** la propia base de datos rechaza modificar o borrar filas de `stock_ledger`, aunque haya un error en el código. Los gramos iniciales también son un movimiento, así que la suma siempre da el restante.
- **Alternativa:** confiar solo en el código de la aplicación.
- **Trade-off:** un error se corrige con otro movimiento, y lo eliminado se oculta en lugar de borrarse (decisión 31).

### 22. Operaciones de una en una
**Aplicada · 2026-12-29**

- **Por qué:** cada transacción empieza con `BEGIN IMMEDIATE`, que reserva la base de datos. Dos clics seguidos en «descontar» no pueden leer el mismo estado y descontar dos veces.
- **Alternativa:** permitir operaciones simultáneas y detectar los conflictos, más rápido con muchos usuarios pero más difícil de entender.
- **Trade-off:** también las lecturas esperan su turno, algo inapreciable con un solo usuario.

### 23. Permitir bobinas en negativo
**Sustituida por la decisión 24 · 2026-12-29**

- **Por qué:** si un trabajo gasta más de lo que consta, la impresión ya ha ocurrido. El negativo muestra que el dato inicial o algún consumo no era exacto.
- **Alternativa:** rechazar el descuento, que dejaría trabajos reales sin registrar.
- **Trade-off:** la interfaz tendrá que avisar claramente de estos casos.

### 24. Varias bobinas por filamento, sin negativos
**Aplicada · 2026-12-29**

- **Por qué:** una bobina real no baja de 0. Cuando se acaba, se pone otra igual y la impresión continúa, así que un filamento puede salir de varias bobinas. Se vacían en orden y cada una tiene su movimiento.
- **Si faltan gramos:** no se descuenta nada. Se añade la segunda bobina o se corrigen los gramos de la primera.
- **Alternativa:** una tabla que guarde el reparto y el punto exacto de cada cambio, más precisa pero excesiva para un caso poco frecuente.
- **Trade-off:** se supone que la primera bobina se gastó hasta 0. Los ajustes se aplican a la última y, si no cuadran, hay que revertir y confirmar de nuevo.

### 25. Volver a pedir los datos después de cada cambio
**Aplicada · 2026-12-29**

- **Por qué:** tras guardar algo, la interfaz pide de nuevo las listas a Python. Así muestra siempre lo que hay en la base de datos, sin repetir cálculos.
- **Alternativa:** una librería como TanStack Query, útil con muchas pantallas y datos, pero con más conceptos que aprender.
- **Trade-off:** se piden datos que quizá no han cambiado, algo inapreciable en local.

### 26. Guardar antes de responder
**Aplicada · 2026-12-29**

- **Por qué:** cada petición es una transacción y se confirma antes de enviar la respuesta (`scope="function"` en FastAPI). Si la interfaz recibe un «correcto», el dato ya está guardado.
- **Alternativa:** el comportamiento normal de FastAPI, que confirma después de responder: podría dar por bueno algo que luego falla.
- **Trade-off:** ninguno apreciable en esta aplicación.

### 27. Una sola página con ventanas
**Sustituida por la decisión 39 (los formularios siguen abriéndose con `<dialog>`) · 2026-12-29**

- **Por qué:** impresora y bobinas caben en una página, y los formularios se abren encima con `<dialog>`, un elemento del navegador que ya gestiona el teclado.
- **Alternativa:** varias páginas con un enrutador, necesario si la aplicación crece bastante.
- **Trade-off:** no se puede enlazar directamente a una bobina.

### 28. Archivo JSON propio, todo o nada
**Sustituida por la 49 · 2026-12-29**

- **Por qué:** un formato sencillo y legible permite probar todo sin la impresora. Si un trabajo del archivo está mal, no se guarda ninguno y se indica qué dato revisar.
- **Alternativa:** importar los correctos y saltar los demás, con riesgo de no darse cuenta de que falta alguno.
- **Trade-off:** no era un formato de Bambu Lab, así que hubo que traducir los datos de la nube.

### 29. Sin interfaz `PrinterConnector`
**Aplicada · 2026-12-29**

- **Por qué:** solo hay una forma de leer trabajos, `bambu_cloud.py`. Entrega objetos `ImportedJob`, y eso basta para separar la lectura del stock.
- **Alternativa:** definir una clase común para todas las conexiones, útil solo si algún día hay más de una.
- **Trade-off:** si se añade otra conexión, habrá que reorganizar un poco el código.

### 30. Python decide si faltan gramos
**Aplicada · 2026-12-29**

- **Por qué:** al descontar, la interfaz solo envía las bobinas elegidas. Si no bastan, Python responde qué filamento falla y la pantalla ofrece añadir otra. Así la regla está en un solo sitio.
- **Alternativa:** calcularlo también en la pantalla, para avisar antes, pero repitiendo la regla en dos lenguajes.
- **Trade-off:** el aviso aparece al pulsar «Descontar», no al elegir la bobina.

### 31. Eliminar oculta, no borra
**Aplicada · 2026-12-29**

- **Por qué:** quien usa la aplicación decide sobre su inventario y puede eliminar bobinas y trabajos. En la base de datos solo se marca la fecha (`deleted_at`): así los trabajos siguen sabiendo qué bobina usaron y las cuentas cuadran.
- **Bobinas:** lo que quedaba se da de baja con un movimiento.
- **Trabajos descontados:** se elige si los gramos vuelven a las bobinas. El trabajo no vuelve a aparecer al traer el historial.
- **Alternativa:** borrar las filas de verdad, más simple pero perdiendo el historial y con sumas que dejarían de cuadrar.
- **Trade-off:** lo eliminado sigue ocupando un poco de espacio, y la aplicación no ofrece aún una papelera para recuperar bobinas.

### 32. Gramos iniciales editables
**Aplicada · 2026-12-29**

- **Por qué:** es fácil equivocarse al dar de alta una bobina. Si se cambia de 1000 g a 750 g, lo que queda baja también 250 g, con su movimiento.
- **Alternativa:** cambiar solo el dato inicial, que dejaría unos gramos restantes falsos.
- **Trade-off:** se rechaza un valor menor que lo ya gastado.

### 33. Gráfico propio en lugar de una librería
**Aplicada · 2026-12-29**

- **Por qué:** solo hace falta un medidor circular con la parte de filamento que queda, y son pocas líneas de SVG. El porcentaje está escrito dentro. Empezó siendo una barra con tres tipos de gramos, que se quitó con la decisión 44.
- **Alternativa:** Recharts u otra librería, útil si añadimos evolución por meses o gráficos con ejes.
- **Trade-off:** un gráfico más complejo sí justificaría una librería.

### 34. Qué cuenta como gastado
**Aplicada · 2026-12-29**

- **Por qué:** el resumen suma los trabajos descontados, también los eliminados sin devolver sus gramos: ese filamento se usó. No cuenta los pendientes, los revertidos ni las bobinas tiradas.
- **Alternativa:** sumar solo los trabajos visibles, con lo que limpiar la lista cambiaría las cifras.
- **Trade-off:** el total puede incluir trabajos que ya no aparecen en la lista.

### 35. Un mueble por material
**Aplicada · 2026-12-29**

- **Para qué sirve:** ver de un vistazo todos los colores que hay de cada tipo de filamento.
- **Cómo:** cada material tiene su mueble de madera, con 4 bobinas por balda, o 5 si hay sitio. Dentro se ordenan por color, como un arcoíris, y al final van los blancos, grises y negros. Una etiqueta indica los gramos y los trabajos de cada una.
- **Las baldas son el fondo del mueble, no elementos aparte.** El dibujo se repite, así que los huecos sin bobinas también tienen balda.
- **Los tamaños dependen del ancho del mueble, no de la ventana** (`@container` en `index.css`).
- **Pasar el ratón agranda la bobina; hacer clic abre su ficha,** con los datos y las acciones.
- **Alternativas probadas y descartadas:** una fila que se recorría hacia los lados, porque no se veían todos los colores a la vez; y paneles planos de color, porque no parecían una estantería.
- **Colocación:** PLA siempre a la izquierda, porque es el más numeroso; los demás, apilados a la derecha.
- **Trade-off:** los muebles ocupan bastante, y una columna puede quedar más larga que la otra.

### 36. Bobinas 3D con CSS y tipografía incluida
**Aplicada · 2026-12-29**

- **Bobinas:** son círculos apilados con profundidad, sin imágenes ni modelos. Muestran cualquier color y el nivel real. Las pequeñas usan menos capas, para que la página vaya fluida.
- **Alternativa:** Three.js, con luces y sombras reales, pero mucho más pesado y complejo.
- **Tipografía:** Bricolage Grotesque, instalada con la aplicación, así que funciona sin conexión.
- **Trade-off:** el 3D con CSS es una aproximación, y la fuente añade un poco de peso.

### 37. Colores neutros en beige
**Aplicada · 2026-12-29**

- **Por qué:** con un fondo neutro, los colores que destacan son los de los filamentos.
- **Cómo:** todos los colores están al principio de `index.css`, con una versión clara y otra oscura. El sistema operativo decide cuál se usa.
- **Alternativa descartada:** un pastel distinto para cada material, que competía con el color de las bobinas.
- **Trade-off:** los materiales se distinguen solo por el nombre del mueble.

### 38. Trabajos por bobina y ranking de colores
**Aplicada · 2026-12-29**

- **Para qué sirve:** saber qué colores se usan más, por ejemplo antes de comprar.
- **Cómo:** no se guarda ningún contador. Se calcula con `stock_ledger`, donde ya consta qué trabajo gastó de qué bobina. Así no puede quedar desfasado.
- **Qué cuenta:** los trabajos descontados. Los pendientes y los revertidos no cuentan. Los eliminados sin devolver sus gramos sí, igual que en el resumen.
- **El ranking agrupa por material y color.** Varias bobinas de PLA Negro son un solo puesto, y un trabajo que gastó dos de ellas cuenta una vez. Incluye las bobinas archivadas y eliminadas.
- **Orden:** por número de trabajos y, si empatan, por gramos.
- **Dos rankings:** los más usados, por número de trabajos, y los más gastados, por gramos. No siempre coinciden: un color puede salir en muchas piezas pequeñas.
- **Alternativa:** ordenar por gramos. Un solo trabajo grande podría poner primero un color que apenas se usa; por eso los gramos se muestran, pero solo desempatan.
- **Trade-off:** se calcula en cada consulta. Con miles de trabajos sigue siendo poco para SQLite.

### 39. Tres vistas en lugar de una página larga
**Aplicada · 2026-12-29**

- **Para qué sirve:** separar Biblioteca, Estadísticas y Trabajos, para que cada pantalla tenga un solo objetivo.
- **Cómo:** cada vista es un enlace con su dirección (`#trabajos`), y `view.ts` muestra la que toca. Así funcionan el botón Atrás y los marcadores, sin instalar nada.
- **Navegación:** en la cabecera flotante o, en pantallas estrechas, abajo. Un número avisa de los trabajos sin descontar y de las revisiones que tocan.
- **Después:** se añadió una cuarta vista, Revisiones (decisión 52).
- **Alternativa:** un enrutador como React Router, útil con muchas páginas o direcciones con datos, pero excesivo para tres vistas.
- **Trade-off:** al cambiar de vista se pierde lo que estaba desplegado, como el detalle de un trabajo.

### 40. Un hueco por color en los muebles
**Aplicada · 2026-12-29**

- **Para qué sirve:** ver cuántas bobinas hay de cada color sin llenar los muebles de repetidas.
- **Cómo:** las del mismo material y color comparten hueco, con un número ("×3") y otra bobina asomando detrás. La etiqueta suma sus gramos. Delante va la menos llena, que suele ser la que se está gastando.
- **Siguen siendo bobinas distintas:** cada una conserva su marca, precio, gramos e historial. En la ficha se elige cuál ver.
- **Qué es el mismo color:** lo decide `color_key`, en Python, y es igual para los muebles, el ranking y la reposición. No distingue mayúsculas ni tiene en cuenta la marca.
- **Los trabajos de la etiqueta son los del color,** como en el ranking, e incluyen bobinas anteriores. Los de cada bobina están en su ficha.
- **Alternativa:** un hueco por bobina; se ve cada una, pero cuesta encontrar los colores.
- **Trade-off:** "Negro" y "Negro mate" son colores distintos, así que hay que escribir el nombre igual.

### 41. Cuándo conviene reponer un color
**Aplicada · 2026-12-29**

- **Para qué sirve:** saber qué pedir antes de quedarse sin filamento. Se avisa con una exclamación en el mueble y con una lista en Estadísticas.
- **Regla:** entre todas las bobinas en uso de ese color queda un cuarto de bobina o menos (250 g si es de 1000 g). Se cambia en `RESTOCK_SHARE`, en `summary.py`.
- **Por qué una parte y no unos gramos fijos:** una bobina de 200 g recién comprada no debe salir como gastada.
- **Archivar y eliminar:** un color con todas sus bobinas archivadas sale como agotado. Si se eliminan, deja de pedirse.
- **Orden:** primero los colores usados en más trabajos.
- **Alternativa:** calcular cuántos días durará según el ritmo de gasto; más útil, pero necesita meses de historial.
- **Trade-off:** también avisa de colores que quizá no se quieran volver a comprar.

### 42. Dibujo propio de la impresora
**Aplicada · 2026-12-29**

- **Para qué sirve:** reconocer la impresora de un vistazo, en la cabecera y en su ventana.
- **Cómo:** `p2s.svg` es un dibujo vectorial, nítido a cualquier tamaño y de pocos KB. `printer-button.tsx` relaciona cada modelo con su imagen; un modelo sin imagen muestra solo el texto.
- **Por qué no la foto oficial:** es de Bambu Lab, y publicarla en el repositorio de GitHub necesitaría su permiso.
- **Alternativa:** que cada usuario suba una foto de su impresora; más personal, pero hay que guardar y servir archivos.
- **Trade-off:** hay que dibujar o conseguir una imagen para cada modelo nuevo.

### 43. Las credenciales nunca entran en el proyecto
**Aplicada · 2026-12-29**

- **Para qué sirve:** que el acceso a la cuenta de Bambu Lab no pueda acabar en GitHub ni en el programa que se reparta.
- **Sin contraseña:** se entra con un código de un solo uso que llega por correo. No se puede filtrar lo que nunca se pide.
- **Vigilante de Git:** `.githooks/pre-commit` revisa cada commit y lo rechaza si ve un pase, una clave, un correo o un archivo privado. Dice en qué archivo está, sin mostrar el dato.
- **El pase de acceso:** lo guarda el Administrador de credenciales de Windows, cifrado y fuera de la carpeta del proyecto. Cada usuario tiene el suyo y el programa empaquetado no lleva ninguno. El correo y el código no se guardan.
- **En los tests:** se usa un almacén en memoria y una nube simulada; ninguno toca la cuenta ni las credenciales reales.
- **Alternativa:** un archivo `.env` ignorado por Git; más sencillo, pero está dentro del proyecto y sin cifrar.
- **Trade-off:** el vigilante busca patrones, así que es una segunda barrera y no una garantía. Hay que activarlo en cada copia del repositorio.

### 44. Un solo dato de gramos
**Aplicada · 2026-12-29 · Sustituye a la 11**

- **Para qué sirve:** ver sin adornos lo que gasta cada trabajo y lo que queda en cada bobina.
- **Por qué:** para saber cuánto queda da igual si se gastó en la pieza o en la purga, y Bambu Lab envía los gramos ya sumados.
- **Cómo:** la migración `0004` sumó impresión, purga y desecho. Los gramos de las bobinas y sus movimientos no cambiaron.
- **Trade-off:** no se puede volver atrás: la suma no se puede separar.

### 45. Historial desde la nube de Bambu Lab
**Aplicada · 2026-12-29**

- **Para qué sirve:** traer todas las impresiones con un botón, aunque se lanzaran desde el móvil con el ordenador apagado.
- **Cómo:** se descarga el historial entero, por páginas, y se guardan solo los trabajos nuevos y terminados. Llegan sin descontar.
- **El color:** la nube envía un código como `FFFFFFFF`. Se le pone el nombre más parecido, para proponer la bobina que se llame igual ("PLA Blanco"). Desde la decisión 56 lo compara `color_key`, así que "PLA White" también coincide.
- **Los eliminados no vuelven:** la nube siempre envía todo, así que reaparecerían cada vez.
- **Alternativa:** leer la impresora por la red local; no necesita cuenta, pero exige tener el ordenador encendido mientras imprime.
- **Trade-off:** no es una vía oficial y puede dejar de funcionar. Cada tres meses, más o menos, hay que pedir otro código. Los gramos son los previstos: si una impresión falla, pueden ser más que los gastados y hay que ajustarlos.

### 46. Trabajos ya contados
**Aplicada · 2026-12-29**

- **Para qué sirve:** traer todo el historial sin que descuente de bobinas cuyos gramos ya se han apuntado.
- **Cómo:** el estado `skipped` deja el trabajo sin movimientos. Se puede marcar uno o todos los pendientes, y descontarlos más adelante.
- **Estadísticas:** cuentan en el gasto total y en el ranking de colores, porque ese filamento se usó.
- **Alternativa:** no traer los trabajos anteriores a una fecha; más simple, pero se perderían las estadísticas.
- **Trade-off:** añade un estado más que hay que entender.

### 47. Migraciones que recrean tablas
**Aplicada · 2026-12-29**

- **Por qué:** para cambiar una regla de una tabla, SQLite obliga a crearla otra vez. Con las relaciones vigiladas a cada paso, borrar la antigua daría error.
- **Cómo:** `upgrade_database` usa una conexión propia sin esa vigilancia, y comprueba todas las relaciones antes de guardar. Si algo falla, no cambia nada.
- **Trade-off:** al recrear una tabla, Alembic pierde sus reglas `CHECK` y hay que repetirlas en la migración. Un test comprueba que siguen ahí.

### 48. Solo la propia interfaz puede dar órdenes
**Aplicada · 2026-12-29**

- **Para qué sirve:** que otra página abierta en el navegador no pueda cambiar ni leer tus datos mientras la aplicación está en marcha.
- **Por qué hacía falta:** el servidor solo escucha en este ordenador, pero el navegador también está en él y puede enviarle peticiones de cualquier web.
- **Cómo:** `main.py` rechaza los cambios que el navegador no marca como venidos de la propia aplicación (`Sec-Fetch-Site`), también los de otra página servida en este ordenador, y las peticiones dirigidas a un nombre que no sea `localhost` o `127.0.0.1`.
- **Alternativa:** usuario y contraseña para entrar; más protección, pero molesto en una aplicación local de una sola persona.
- **Trade-off:** no protege de otros programas instalados en el ordenador. Tampoco se puede abrir desde el móvil, porque usaría otra dirección.

### 49. Trabajos a mano en vez de archivos
**Aplicada · 2026-12-29 · Sustituye a la 28**

- **Para qué sirve:** apuntar una impresión que no está en Bambu Lab o seguir usando la aplicación si esa conexión falla.
- **Cómo:** se escriben el nombre, la fecha, las bobinas y los gramos. Se descuenta al guardar, porque ya se sabe de qué bobina salió. Después se puede ajustar, revertir o eliminar como cualquier otro.
- **Por qué se quitó el archivo JSON:** servía para probar la aplicación antes de conectarla. Con el historial real, solo añadía un botón y código.
- **Alternativa:** mantener los archivos, útiles para cargar muchos trabajos de golpe.
- **Trade-off:** si la conexión con Bambu Lab falla, hay que apuntar los trabajos de uno en uno.

### 50. Dinero gastado
**Aplicada · 2026-12-29**

- **Para qué sirve:** saber cuánto ha costado lo impreso, en Estadísticas y sin destacar.
- **Cómo:** cuesta lo gastado, no la bobina entera: 100 g de una bobina de 1000 g y 20 € son 2 €. Los trabajos sin bobina, como los ya contados, usan el precio medio por gramo de las bobinas que hay.
- **En cada trabajo:** se ve su coste aproximado bajo los gramos. La regla está una sola vez, en `db/costs.py`: el total de Estadísticas es la suma de los trabajos que han gastado filamento.
- **Lo pagado por las bobinas** aparece aparte: es la suma de sus precios, archivadas incluidas y eliminadas no.
- **Alternativa:** enseñar solo lo pagado; más simple, pero cuenta filamento sin usar.
- **Trade-off:** es una estimación si hay muchos trabajos sin bobina o bobinas sin precio.

### 51. Duración de los trabajos
**Aplicada · 2026-12-29**

- **Para qué sirve:** ver cuánto tardó cada impresión y, si falló, cuánto llevaba.
- **Cómo:** se guarda la hora de inicio y la duración se calcula restando. Al traer el historial, los trabajos antiguos se completan sin tocar sus gramos ni su estado.
- **Total en Estadísticas:** suma todos los trabajos de la lista, también los fallidos y los que están sin descontar.
- **Alternativa:** guardar los minutos ya calculados; ahorra una resta, pero se pierde la hora de inicio.
- **Trade-off:** incluye las pausas. Los trabajos añadidos a mano no la tienen.

### 52. Recordatorios de las revisiones
**Aplicada · 2026-12-29**

- **Para qué sirve:** saber cuándo toca cada revisión que recomienda Bambu Lab, qué hay que hacer y dónde está la guía oficial.
- **Cómo:** la lista está en `domain/maintenance.py`, con los plazos de la wiki de la P2S. El uso sale del historial: días, horas impresas o gramos, según la revisión. En la base de datos solo se guardan los días en que se hizo cada una.
- **Plazos según el uso:** los de los ejes dependen de las horas de impresión al día, calculadas con los últimos 60 días. Si Bambu Lab da un margen, se avisa al principio.
- **Sin marcar:** se cuenta desde el primer día con la impresora. Es un dato obligatorio al configurarla; si falta en una guardada antes, se pide al entrar en Revisiones y, mientras tanto, se cuenta desde el primer trabajo.
- **Historial:** cada revisión guarda todas sus fechas, una por día como máximo, y el plazo cuenta desde la más reciente. Una fecha puesta por error se borra de verdad: no afecta al stock, así que no necesita la auditoría de los gramos.
- **Alternativas:** guardar la lista en la base de datos, para editarla desde la aplicación, a cambio de más pantallas; o avisar con Windows, que exige un programa siempre abierto.
- **Trade-off:** el aviso solo se ve al abrir la aplicación. Si Bambu Lab cambia un plazo, hay que cambiarlo en el código. Lo impreso antes del primer trabajo del historial no cuenta para la cuchilla ni el filtro.

### 53. Grupos de trabajos
**Aplicada · 2026-12-29**

- **Para qué sirve:** ver como una sola cosa las impresiones que forman un conjunto, con su filamento, coste y tiempo totales.
- **Cómo:** cada trabajo guarda el grupo al que pertenece. En la lista, el grupo ocupa el lugar de su trabajo más reciente y, al pulsarlo, salen los suyos con sus acciones de siempre.
- **Solo informa:** el stock y las estadísticas siguen contando cada trabajo por separado. Agrupar o deshacer un grupo nunca mueve gramos.
- **Un trabajo, un grupo:** si pudiera estar en varios, sus gramos saldrían repetidos.
- **Los fallidos suman:** así se ve lo que costó de verdad el conjunto.
- **Alternativas:** unir los trabajos en uno solo, que rompería su historial de movimientos y volvería a traerlos de Bambu Lab; o agrupar solo por nombres parecidos, que podría equivocarse.
- **Trade-off:** hay que agrupar a mano.

### 54. Trabajos repetidos
**Aplicada · 2026-12-30**

- **Para qué sirve:** contar las repeticiones que Bambu Lab no envía como un trabajo nuevo. Se indica a mano cuántas veces se imprimió.
- **Cómo:** el trabajo guarda las veces y sus gramos pasan a ser los de todas. Así, el coste, los grupos, las revisiones y las estadísticas suman bien sin reglas nuevas. El tiempo también se multiplica.
- **Con el stock:** si está sin descontar, se restará todo al descontarlo. Si ya lo estaba, la diferencia se anota como un ajuste en `stock_ledger`, en la última bobina usada. Si no hay gramos suficientes, no cambia nada.
- **Recuentos:** un trabajo impreso 3 veces cuenta como 3 en las estadísticas, los rankings y las bobinas.
- **Alternativa:** crear una copia por repetición; cada una podría tener su fecha y su bobina, pero llenaría la lista. Para eso ya sirve "Añadir trabajo".
- **Trade-off:** todas las veces comparten la fecha de la original. Las revisiones que cuentan horas o gramos las suman en ese día.

### 55. Copias de seguridad
**Aplicada · 2026-12-30**

- **Para qué sirve:** no perder los datos si falla el ordenador, y llevarlos a otro.
- **Dónde está la base de datos:** en una carpeta fija, no en una que elija el usuario. Así no se pierde al moverla y no la daña un servicio de sincronización, como OneDrive, mientras está abierta. Lo que elige el usuario es dónde guarda sus copias.
- **Guardar:** descarga un archivo con todos los datos. Usa la función de copia de SQLite, que funciona con la aplicación en marcha.
- **Restaurar:** la copia se comprueba y se pone al día en un archivo temporal. Solo si es válida sustituye a los datos, y antes se guarda lo que había en `antes-de-restaurar-….db`.
- **Seguridad:** se rechazan archivos dañados, de una versión más nueva o con tablas o reglas distintas de las nuestras. El acceso a Bambu Lab no va en la copia: sigue en Windows.
- **Alternativa:** exportar a JSON o Excel; se podría leer con otros programas, pero habría que programar cómo volver a cargarlo todo sin perder movimientos.
- **Trade-off:** restaurar sustituye, no mezcla dos inventarios. La copia no está cifrada: quien la tenga puede ver tu inventario.

### 56. Español e inglés
**Aplicada · 2026-12-30**

- **Para qué sirve:** que pueda usarla quien no sabe español.
- **Cómo:** cada texto lleva sus dos versiones juntas, `t("Bobina", "Spool")`, tanto en Python como en la interfaz. Así se ve al momento si falta una, y un test busca textos sin traducir.
- **Qué idioma se usa:** la primera vez, el de Windows. Después, el que se elija al pie de la aplicación, guardado en `language.txt`, junto a la base de datos.
- **Por qué lo guarda Python:** la ventana del programa no recuerda nada al cerrarse. Además, los errores y las revisiones se escriben en Python. La interfaz lo pregunta antes de cargarse y, al cambiarlo, se recarga entera.
- **Proponer la bobina sigue igual:** `color_key` traduce los colores conocidos, así que "PLA White" y "PLA Blanco" son el mismo. También se agrupan en el mueble y en los rankings.
- **Alternativa:** una librería como i18next, con un archivo por idioma; es mejor con muchos idiomas o traductores, pero aquí obligaría a buscar cada texto en otro archivo.
- **Trade-off:** un tercer idioma obligaría a tocar todos los textos. Lo ya guardado, como el nombre de un filamento o una nota del historial, no se traduce. Los precios siguen en euros.
