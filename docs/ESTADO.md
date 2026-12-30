# Estado del proyecto

Punto de partida para continuar. Última actualización: 2026-12-30.

## Para retomarlo
1. Abre la aplicación con `Abrir Bambu Tracker.bat`.
2. Lee "Siguiente paso", más abajo.
3. En Claude Code, escribe: *"Lee `docs/ESTADO.md` y continuamos por el siguiente paso"*.

## Qué está hecho

| Parte | Estado |
|---|---|
| Base de datos, movimientos de stock y sus reglas | Hecho |
| Impresora: guardar nombre y modelo | Hecho |
| Bobinas: crear, editar, corregir gramos, archivar, eliminar y ver su historial | Hecho |
| Trabajos: traer de Bambu Lab, añadir a mano, descontar, marcar como ya contados, ajustar, revertir y eliminar | Hecho |
| Estadísticas: lo que queda, lo gastado en gramos y en dinero, lo pagado por las bobinas, las horas de impresión, qué reponer y rankings de colores | Hecho |
| Repeticiones: indicar a mano cuántas veces se imprimió un trabajo | Hecho |
| Grupos de trabajos que forman un mismo conjunto, con sus totales | Hecho |
| Bobinas repetidas agrupadas por color, con aviso cuando queda poco | Hecho |
| Recordatorios de las revisiones de la impresora, con su historial y enlaces a la guía oficial | Hecho |
| Interfaz en cuatro vistas, con un mueble por material | Hecho |
| Conexión con la nube de Bambu Lab | Hecho y probado con la cuenta real |
| Guardar y restaurar una copia de los datos | Hecho |
| Un único programa de Windows | **Pendiente**, después del MVP |

Se cumplen los criterios de aceptación de `docs/SPEC.md`.

## Siguiente paso: un único programa
Está descrito más abajo. Antes, conviene dejar el inventario al día:
1. Apunta en cada bobina lo que le queda hoy, con "Corregir gramos".
2. En Trabajos, pulsa "Marcar todos como ya contados". Desde entonces, solo hay que descontar los trabajos nuevos.

## Historial de Bambu Lab
**Probado con la cuenta real el 2026-12-29:** aparecen todos los trabajos. Falta confirmar que los gramos y los colores se parecen a los reales.

Cosas que se sabe de esos datos:
- Los gramos son los previstos e incluyen la purga. En una impresión fallida pueden ser más que los gastados.
- La duración es el tiempo entre el inicio y el final, con las pausas incluidas. Falta confirmar con trabajos reales que coincide, sobre todo en los fallidos.
- El pase de acceso dura unos tres meses. Después la aplicación vuelve a pedir el código.
- Se traen los trabajos de todas las impresoras de la cuenta. Con más de una, habría que separarlos.
- La red local se descartó: el ordenador suele estar apagado y la impresora no tiene memoria USB.

Fuentes: [historial de la nube](https://github.com/Doridian/OpenBambuAPI/blob/main/cloud-http.md), [ha-bambulab](https://github.com/greghesp/ha-bambulab/blob/main/docs/setup.mdx).

**Seguridad:** el correo y los códigos se escriben solo en la aplicación. Nunca en el chat, en el código ni en Git.

## Un único programa
PyInstaller reunirá Python y la interfaz compilada en un programa con ventana propia. Está explicado en la decisión 19 de `Arquitectura.md`.

1. Python sirve la interfaz compilada: **hecho**. Se prueba con `npm run build` y abriendo `http://127.0.0.1:8000`.
2. Datos en `%LOCALAPPDATA%\Bambu Tracker`, con copia automática antes de cada migración: **hecho**. El desarrollo sigue usando `backend/data`.
3. Ventana propia y arranque: **hecho**. Se prueba con `npm run build` y, desde `backend/`, `.venv\Scripts\python -m app.desktop`.
4. Script que genera el programa, y prueba sin Python ni Node: **hecho**. Desde `backend/`, `.venv\Scripts\python build_program.py`; el resultado queda en `dist/Bambu Tracker`.
5. Acceso directo y documentación: **siguiente**.

## Dónde está cada cosa
- **Reglas de stock:** `backend/app/db/ledger.py`. Es el único archivo que cambia gramos.
- **Protección frente a otras webs:** `backend/app/main.py`
- **Rutas:** `backend/app/api/`
- **Revisiones de la impresora (plazos, pasos y enlaces):** `backend/app/domain/maintenance.py`
- **Conexión con Bambu Lab:** `backend/app/connectors/bambu_cloud.py`
- **Vistas y piezas visuales:** `frontend/src/components/`
- **Colores y medidas de los muebles:** `frontend/src/index.css`
- **Tus datos:** `backend/data/bambu-tracker.db`. No está en Git: guarda una copia de vez en cuando, con el botón del pie de la aplicación.

## Decisiones de diseño que mantener
- Muebles de madera, uno por material, con 4 o 5 bobinas por balda. PLA a la izquierda y los demás a la derecha.
- Tonos neutros en beige: el color lo ponen los filamentos.
- Animaciones, pero sin grandes zonas del color de la bobina ni listas que se recorran hacia los lados.

## Limitaciones conocidas
- Las revisiones se avisan solo al abrir la aplicación. Sus plazos se consultaron el 2026-12-29 mediante un buscador, porque la wiki no permite la lectura automática: conviene comprobarlos en los enlaces.
- La revisión del desecante sigue la guía del AMS 2 Pro. Falta confirmar qué AMS tienes.
- El dinero gastado, también el de cada trabajo, es aproximado: los trabajos sin bobina usan el precio medio de las que hay. Solo cuenta el filamento, no la luz ni el desgaste.
- La interfaz no tiene tests automáticos: se comprobó con un recorrido en Chrome. Las reglas de stock sí tienen tests en Python.
