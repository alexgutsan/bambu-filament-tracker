# Arquitectura y decisiones

Qué usa Bambu Tracker, para qué sirve cada pieza, por qué se eligió y a qué renunciamos con cada elección (*trade-off*).

- **Qué debe hacer la aplicación:** `docs/SPEC.md`
- **Cómo se organiza el código:** `.claude/rules/architecture.md`
- **Por qué está hecho así:** este documento

Estados: **Aplicada** (ya está en el proyecto) · **Acordada** (decidida, pendiente de construir).

## Mapa del proyecto

| Archivo o carpeta | Para qué sirve |
|---|---|
| `src/app/layout.tsx` | Estructura común a todas las páginas |
| `src/app/page.tsx` | Página de inicio |
| `src/app/globals.css` | Colores del tema claro y oscuro |
| `src/app/icon.svg` | Icono de la pestaña del navegador |
| `src/components/` | Piezas visuales reutilizables |
| `package.json` | Dependencias y comandos del proyecto |
| `package-lock.json` | Versiones exactas instaladas; lo genera npm |
| `AGENTS.md` | Avisos para la IA sobre esta versión; lo genera Next.js |
| `next.config.ts` | Configuración de Next.js; conecta Tailwind |
| `tsconfig.json` | Configuración de TypeScript |
| `eslint.config.mjs` | Reglas de detección de errores |
| `.prettierignore` | Archivos que Prettier no debe formatear |

## Herramientas

| Herramienta | Para qué sirve | Estado |
|---|---|---|
| Next.js y React | Interfaz y servidor | Aplicada |
| TypeScript | Detectar errores de tipos antes de ejecutar | Aplicada |
| Tailwind CSS | Estilos | Aplicada |
| Motion | Animaciones | Aplicada |
| ESLint | Detectar errores y malas prácticas | Aplicada |
| Prettier | Formato uniforme del código | Aplicada |
| SQLite | Guardar los datos | Acordada (paso 2) |
| Drizzle ORM | Tablas, consultas y migraciones | Acordada (paso 2) |
| Vitest | Tests | Acordada (paso 2) |

## Decisiones

### 1. Next.js para interfaz y servidor
**Aplicada · 2026-12-29**

- **Por qué:** un solo proyecto, un lenguaje y un comando para arrancarlo todo.
- **Alternativa:** React con Vite y un servidor aparte. Cada pieza es más simple, pero hay que coordinar dos.
- **Trade-off:** Next.js tiene más conceptos que aprender, como qué se ejecuta en el servidor y qué en el navegador.

### 2. TypeScript en lugar de JavaScript
**Aplicada · 2026-12-29**

- **Por qué:** detecta errores como confundir un texto con un número de gramos.
- **Alternativa:** JavaScript, con menos que escribir y menos protección.
- **Trade-off:** hay que declarar la forma de los datos. Usamos la versión 5 porque el ESLint de Next.js aún no admite la 7.

### 3. Tailwind CSS para los estilos
**Aplicada · 2026-12-29**

- **Por qué:** el estilo se lee junto al componente. Los colores tienen nombre (`fondo`, `acento`) y se cambian en un único archivo.
- **Alternativas:** CSS tradicional, o una librería de componentes ya hechos, más rápida pero con menos control visual.
- **Trade-off:** las listas de clases pueden ser largas.

### 4. Motion para las animaciones
**Aplicada · 2026-12-29**

- **Por qué:** facilita animar datos, como el nivel de una bobina. Es el nombre actual de Framer Motion: se instala como `motion`.
- **Alternativa:** animaciones CSS, sin dependencias, pero más laboriosas al coordinar cambios.
- **Trade-off:** añade código al navegador, y los componentes animados necesitan `"use client"`. Se respeta la opción del sistema de reducir el movimiento.

### 5. Fuentes del sistema
**Aplicada · 2026-12-29**

- **Por qué:** no hay que descargar nada y el proyecto se compila sin conexión.
- **Alternativa:** Google Fonts, con más personalidad, pero con una descarga al compilar.
- **Trade-off:** el texto se ve algo distinto en cada sistema operativo.

### 6. ESLint 9 y no la última versión
**Aplicada · 2026-12-29**

- **Por qué:** tres plugins que usa la configuración de Next.js solo declaran compatibilidad hasta la 9.
- **Alternativa:** ESLint 10. Funcionó al probarla, pero con avisos de incompatibilidad al instalar.
- **Trade-off:** habrá que actualizar cuando los plugins la admitan.

### 7. SQLite como base de datos
**Acordada · paso 2**

- **Por qué:** es un archivo local, suficiente para una persona y fácil de copiar como respaldo.
- **Alternativa:** PostgreSQL, mejor con muchos usuarios a la vez, pero exige mantener un servidor.
- **Trade-off:** no es la opción adecuada si algún día se convierte en un servicio en la nube multiusuario.

### 8. Drizzle ORM para acceder a los datos
**Acordada · paso 2**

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

- **Por qué:** la aplicación no tiene usuarios ni contraseña. Next.js escucha por defecto en toda la red local, así que se limita con `--hostname localhost`.
- **Alternativa:** abrirla a la red para verla desde el móvil, pero cualquiera en ella podría cambiar el stock.
- **Trade-off:** no se puede usar desde otros dispositivos.
