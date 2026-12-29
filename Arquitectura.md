# Arquitectura y decisiones

Qué usa Bambu Tracker, para qué sirve cada pieza, por qué se eligió y a qué renunciamos con cada elección (*trade-off*).

- **Qué debe hacer la aplicación:** `docs/SPEC.md`
- **Cómo se organiza el código:** `.claude/rules/architecture.md`
- **Por qué está hecho así:** este documento

Estados: **Aplicada** (ya está en el proyecto) · **Acordada** (decidida, pendiente de construir) · **Sustituida** (ya no se usa; se conserva para recordar el motivo).

## Cómo encajan las piezas

```text
Navegador ──> frontend (React, puerto 3000) ──/api──> backend (FastAPI, puerto 8000) ──> SQLite
              muestra datos y envía formularios       aplica las reglas de stock          guarda los datos
```

## Tablas

```text
printers ──< print_jobs ──< job_usages >── spools
                  │                          │
                  └──────< stock_ledger >────┘
```

`──<` significa «uno tiene varios»: una impresora tiene varios trabajos.

| Tabla | Qué guarda |
|---|---|
| `printers` | Impresoras. El estado de la conexión no se guarda: se consultará en directo |
| `spools` | Bobinas y sus gramos restantes |
| `print_jobs` | Trabajos importados y si están pendientes, descontados o revertidos |
| `job_usages` | Impresión, purga y desecho de cada filamento de un trabajo |
| `stock_ledger` | Movimientos de cada bobina |

## Mapa del proyecto

| Archivo o carpeta | Para qué sirve |
|---|---|
| `Abrir Bambu Tracker.bat` | Arranca la aplicación con doble clic, sin escribir comandos |
| `backend/app/main.py` | Arranque del servidor; reúne las rutas |
| `backend/app/api/` | Rutas de impresoras, bobinas y trabajos, y validación de lo que llega |
| `backend/app/connectors/json_file.py` | Lee trabajos de un archivo JSON |
| `backend/app/domain/consumption.py` | Reglas de consumo en Python puro |
| `backend/app/db/models.py` | Definición de las tablas |
| `backend/app/db/ledger.py` | Alta, descuento, ajuste, corrección y reversión: lo único que cambia el stock |
| `backend/app/db/database.py` | Conexión con SQLite y aplicación de migraciones |
| `backend/app/db/types.py` | Conversión de decimales y fechas para SQLite |
| `backend/app/db/migrations/` | Historial de cambios de las tablas |
| `backend/data/` | Tus datos; no se suben a Git |
| `backend/tests/` | Tests |
| `ejemplos/trabajos.json` | Archivo de muestra para probar la importación |
| `backend/requirements.txt` | Dependencias de la aplicación |
| `backend/requirements-dev.txt` | Lo anterior más las herramientas de desarrollo |
| `backend/pyproject.toml` | Configuración de pytest y Ruff |
| `backend/.venv/` | Entorno virtual con las dependencias instaladas; no se sube a Git |
| `frontend/index.html` | Página HTML donde se carga React |
| `frontend/src/main.tsx` | Punto de entrada de la interfaz |
| `frontend/src/app.tsx` | Página principal: carga los datos y muestra impresora, bobinas y trabajos |
| `frontend/src/api.ts` | Único archivo que habla con Python |
| `frontend/src/format.ts` | Formato español de gramos, precios y fechas |
| `frontend/src/styles.ts` | Estilo común de los botones |
| `frontend/src/components/` | Piezas visuales reutilizables |
| `frontend/src/index.css` | Colores del tema claro y oscuro |
| `frontend/package.json` | Dependencias y comandos de la interfaz |
| `frontend/package-lock.json` | Versiones exactas instaladas; lo genera npm |
| `frontend/vite.config.ts` | Configuración de Vite; envía `/api` a Python |
| `frontend/tsconfig.json` | Configuración de TypeScript |
| `frontend/.oxlintrc.json` | Reglas de detección de errores |

## Herramientas

| Herramienta | Para qué sirve | Estado |
|---|---|---|
| FastAPI | Crear las rutas del servidor y validar los datos | Aplicada |
| Uvicorn | Programa que ejecuta FastAPI | Aplicada |
| pytest y HTTPX2 | Tests; HTTPX2 permite probar las rutas | Aplicada |
| Ruff | Errores y formato de Python | Aplicada |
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
**Aplicada · 2026-12-29**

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
**Aplicada · 2026-12-29**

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
**Aplicada, falta la impresora real (paso 5) · 2026-12-29**

- **Por qué:** permite construir y probar el descuento sin depender de la red ni del firmware. La lectura queda aislada en `backend/app/connectors/`.
- **Alternativa:** empezar por la P2S, para descubrir antes sus límites, pero bloqueando el resto si falla.
- **Trade-off:** no sabremos qué datos da realmente la impresora hasta el paso 5.

### 14. Aplicación accesible solo desde este ordenador
**Aplicada · 2026-12-29**

- **Por qué:** la aplicación no tiene usuarios ni contraseña. Uvicorn y Vite escuchan por defecto solo en este ordenador, y así se mantienen.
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

### 19. Un único programa al final
**Acordada · después del MVP**

- **Por qué:** para usar la aplicación no debería hacer falta abrir dos terminales ni instalar Python o Node.js.
- **Cómo:** al compilar, la interfaz se convierte en archivos normales que FastAPI puede servir, así que queda un solo proceso. Después, PyInstaller lo reúne en un programa de Windows.
- **Ya preparado:** las dependencias de desarrollo están separadas, la aplicación crea sus tablas al arrancar y `BAMBU_TRACKER_DB` permite cambiar dónde se guardan los datos.
- **Alternativa:** Docker, útil para un servidor, pero obliga a instalar Docker en cada ordenador.
- **Trade-off:** el programa ocupará bastante más que el código, y Windows puede mostrar un aviso al abrirlo si no está firmado.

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
**Aplicada · 2026-12-29**

- **Por qué:** impresora y bobinas caben en una página, y los formularios se abren encima con `<dialog>`, un elemento del navegador que ya gestiona el teclado.
- **Alternativa:** varias páginas con un enrutador, necesario si la aplicación crece bastante.
- **Trade-off:** no se puede enlazar directamente a una bobina.

### 28. Archivo JSON propio, todo o nada
**Aplicada · 2026-12-29**

- **Por qué:** un formato sencillo y legible permite probar todo sin la impresora. Si un trabajo del archivo está mal, no se guarda ninguno y se indica qué dato revisar.
- **Alternativa:** importar los correctos y saltar los demás, con riesgo de no darse cuenta de que falta alguno.
- **Trade-off:** no es un formato de Bambu Lab; el paso 5 tendrá que traducir los datos de la impresora.

### 29. Sin interfaz `PrinterConnector` por ahora
**Aplicada · 2026-12-29**

- **Por qué:** solo hay una forma de leer trabajos. Todas entregarán objetos `ImportedJob`, y eso basta para separar la lectura del stock.
- **Alternativa:** definir ya una clase común, sin saber todavía cómo funciona la conexión con la P2S.
- **Trade-off:** quizá haya que reorganizar un poco el código en el paso 5.

### 30. Python decide si faltan gramos
**Aplicada · 2026-12-29**

- **Por qué:** al descontar, la interfaz solo envía las bobinas elegidas. Si no bastan, Python responde qué filamento falla y la pantalla ofrece añadir otra. Así la regla está en un solo sitio.
- **Alternativa:** calcularlo también en la pantalla, para avisar antes, pero repitiendo la regla en dos lenguajes.
- **Trade-off:** el aviso aparece al pulsar «Descontar», no al elegir la bobina.

### 31. Eliminar oculta, no borra
**Aplicada · 2026-12-29**

- **Por qué:** quien usa la aplicación decide sobre su inventario y puede eliminar bobinas y trabajos. En la base de datos solo se marca la fecha (`deleted_at`): así los trabajos siguen sabiendo qué bobina usaron y las cuentas cuadran.
- **Bobinas:** lo que quedaba se da de baja con un movimiento.
- **Trabajos descontados:** se elige si los gramos vuelven a las bobinas. Al importar otra vez su archivo, el trabajo reaparece.
- **Alternativa:** borrar las filas de verdad, más simple pero perdiendo el historial y con sumas que dejarían de cuadrar.
- **Trade-off:** lo eliminado sigue ocupando un poco de espacio, y la aplicación no ofrece aún una papelera para recuperar bobinas.

### 32. Gramos iniciales editables
**Aplicada · 2026-12-29**

- **Por qué:** es fácil equivocarse al dar de alta una bobina. Si se cambia de 1000 g a 750 g, lo que queda baja también 250 g, con su movimiento.
- **Alternativa:** cambiar solo el dato inicial, que dejaría unos gramos restantes falsos.
- **Trade-off:** se rechaza un valor menor que lo ya gastado.
