# Estado del proyecto

Punto de partida para continuar. Última actualización: 2026-12-29.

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
| Trabajos: traer de Bambu Lab o de un archivo, descontar, marcar como ya contados, ajustar, revertir y eliminar | Hecho |
| Estadísticas: lo que queda, lo gastado, qué reponer y ranking de colores | Hecho |
| Bobinas repetidas agrupadas por color, con aviso cuando queda poco | Hecho |
| Interfaz en tres vistas, con un mueble por material | Hecho |
| Conexión con la nube de Bambu Lab | Hecho, **falta probarla con la cuenta real** |
| Un único programa de Windows | **Pendiente**, después del MVP |

Se cumplen los criterios de aceptación de `docs/SPEC.md`.

## Siguiente paso: traer el historial real
1. En Trabajos, pulsa "Traer de Bambu Lab", escribe tu correo y el código que recibas.
2. Comprueba que aparecen todos los trabajos, también los fallidos, y que los gramos encajan.
3. Apunta en cada bobina lo que le queda hoy, con "Corregir gramos".
4. Pulsa "Marcar todos como ya contados". Desde entonces, solo hay que descontar los trabajos nuevos.

**Sin comprobar con la cuenta real:** que la nube entregue el historial completo. La paginación (`after`) sale de documentación no oficial. Si faltan trabajos, la aplicación dice cuántos.

Cosas que se sabe de esos datos:
- Los gramos son los previstos e incluyen la purga. En una impresión fallida pueden ser más que los gastados.
- El pase de acceso dura unos tres meses. Después la aplicación vuelve a pedir el código.
- Se traen los trabajos de todas las impresoras de la cuenta. Con más de una, habría que separarlos.
- La red local se descartó: el ordenador suele estar apagado y la impresora no tiene memoria USB.

Fuentes: [historial de la nube](https://github.com/Doridian/OpenBambuAPI/blob/main/cloud-http.md), [ha-bambulab](https://github.com/greghesp/ha-bambulab/blob/main/docs/setup.mdx).

**Seguridad:** el correo y los códigos se escriben solo en la aplicación. Nunca en el chat, en el código ni en Git.

## Después: un único programa
FastAPI servirá la interfaz ya compilada y PyInstaller lo reunirá todo en un programa. Está explicado en la decisión 19 de `Arquitectura.md`.

## Dónde está cada cosa
- **Reglas de stock:** `backend/app/db/ledger.py`. Es el único archivo que cambia gramos.
- **Rutas:** `backend/app/api/`
- **Conexión con Bambu Lab:** `backend/app/connectors/bambu_cloud.py`
- **Vistas y piezas visuales:** `frontend/src/components/`
- **Colores y medidas de los muebles:** `frontend/src/index.css`
- **Tus datos:** `backend/data/bambu-tracker.db`. No está en Git: haz una copia de vez en cuando.
- **Datos de prueba:** `ejemplos/trabajos.json`

## Decisiones de diseño que mantener
- Muebles de madera, uno por material, con 4 o 5 bobinas por balda.
- Tonos neutros en beige: el color lo ponen los filamentos.
- Animaciones, pero sin grandes zonas del color de la bobina ni listas que se recorran hacia los lados.

## Limitaciones conocidas
- Los muebles de una misma fila tienen la misma altura. Si uno tiene muchas más bobinas, el otro muestra baldas vacías.
- La interfaz no tiene tests automáticos: se comprobó con un recorrido en Chrome. Las reglas de stock sí tienen tests en Python.
