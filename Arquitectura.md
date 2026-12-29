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

SQLite se añade en el paso 2.

## Mapa del proyecto

| Archivo o carpeta | Para qué sirve |
|---|---|
| `backend/app/main.py` | Servidor de Python y sus rutas |
| `backend/tests/` | Tests |
| `backend/requirements.txt` | Dependencias de Python |
| `backend/pyproject.toml` | Configuración de pytest y Ruff |
| `backend/.venv/` | Entorno virtual con las dependencias instaladas; no se sube a Git |
| `frontend/index.html` | Página HTML donde se carga React |
| `frontend/src/main.tsx` | Punto de entrada de la interfaz |
| `frontend/src/app.tsx` | Página de inicio |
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
| SQLite | Guardar los datos | Acordada (paso 2) |
| SQLAlchemy | Tablas y consultas desde Python | Acordada (paso 2) |
| Alembic | Migraciones: cambios versionados de las tablas | Acordada (paso 2) |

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
**Acordada · paso 2**

- **Por qué:** es un archivo local, suficiente para una persona y fácil de copiar como respaldo.
- **Alternativa:** PostgreSQL, mejor con muchos usuarios a la vez, pero exige mantener un servidor.
- **Trade-off:** no es la opción adecuada si algún día se convierte en un servicio en la nube multiusuario.

### 8. Drizzle ORM para acceder a los datos
**Sustituida por la decisión 17 antes de instalarse · 2026-12-29**

- **Por qué:** las tablas se definen en TypeScript, con consultas parecidas a SQL y migraciones versionadas.
- **Alternativas:** SQL directo, sin dependencias pero con menos ayuda de tipos; o Prisma, más completo pero con más herramientas propias.
- **Trade-off:** conviene entender algo de SQL.

### 9. Libro de movimientos para el stock
**Acordada · paso 2**

- **Por qué:** cada gasto, ajuste o reversión añade una línea a `stock_ledger`, así que siempre se sabe por qué cambió una bobina. `remaining_grams` se actualiza en la misma transacción: se guardan ambos cambios o ninguno.
- **Alternativas:** cambiar solo el número de gramos, más simple pero sin historial; o calcular siempre el restante sumando movimientos, sin dato repetido pero con consultas más complejas.
- **Trade-off:** el restante queda guardado en dos formas, y los tests deben comprobar que coinciden.

### 10. Evitar duplicados en la tabla de trabajos
**Acordada · paso 2**

- **Por qué:** `(printer_id, external_job_id)` identifica un trabajo. Un trabajo con dos colores genera dos movimientos, por lo que la clave no puede ser única en `stock_ledger`.
- **Alternativa:** detectar duplicados por nombre y fecha, menos fiable porque se puede repetir una impresión.
- **Trade-off:** cada importador debe aportar un identificador estable.

### 11. Tres tipos de gramos
**Acordada · paso 2**

- **Impresión:** la pieza, incluidos los soportes.
- **Purga:** lo expulsado al cambiar de filamento, incluida la torre de purga.
- **Desecho:** cualquier otra pérdida, como los restos de una impresión fallida.
- **Por qué:** permite ver en qué se va el filamento y no solo cuánto se gasta.
- **Alternativa:** un único total, más simple pero sin ese desglose.
- **Trade-off:** la impresora quizá no dé los tres datos por separado; algunos podrían ser estimados o manuales.

### 12. Confirmar la bobina antes de descontar
**Acordada · paso 4**

- **Por qué:** el historial puede indicar «PLA negro», pero no cuál de dos bobinas negras se usó.
- **Alternativa:** elegirla automáticamente, más cómodo pero con riesgo de descontar de la equivocada.
- **Trade-off:** requiere un paso manual por trabajo.

### 13. Historial de prueba antes que la impresora real
**Acordada · pasos 4 y 5**

- **Por qué:** permite construir y probar el descuento sin depender de la red ni del firmware. La lectura queda aislada en `PrinterConnector`.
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
**Acordada · paso 2**

- **Por qué:** las tablas se definen como clases de Python y los cambios quedan versionados. Son herramientas muy usadas y documentadas.
- **Alternativas:** el módulo `sqlite3` de Python, sin dependencias pero con más SQL manual y migraciones propias; o SQLModel, más breve pero con otra capa por encima de SQLAlchemy.
- **Trade-off:** SQLAlchemy tiene conceptos propios que aprender, como la sesión.

### 18. Entorno virtual y `requirements.txt`
**Aplicada · 2026-12-29**

- **Por qué:** `.venv` aísla el proyecto del resto de Python del ordenador, con herramientas que ya incluye Python.
- **Alternativas:** Conda, pensado sobre todo para ciencia de datos; o uv, más rápido pero otra herramienta que instalar.
- **Trade-off:** se fijan las versiones de las dependencias directas, pero no las de las que ellas instalan.
