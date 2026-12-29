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
| Trabajos: importar desde JSON, descontar, ajustar, revertir y eliminar | Hecho |
| Estadísticas: lo que queda, en qué se gasta, qué reponer y ranking de colores | Hecho |
| Bobinas repetidas agrupadas por color, con aviso cuando queda poco | Hecho |
| Interfaz en tres vistas, con un mueble por material | Hecho |
| Conexión con la P2S real | **Pendiente** |
| Un único programa de Windows | **Pendiente**, después del MVP |

Se cumplen los criterios de aceptación de `docs/SPEC.md` con trabajos importados desde un archivo.

## Siguiente paso: conectar la P2S
Antes de escribir código hay que averiguar qué datos entrega de verdad la impresora:
- ¿Qué formas de conexión permite su firmware? ¿Necesita modo desarrollador o la nube de Bambu Lab?
- ¿Guarda un historial de trabajos, o solo informa de lo que imprime en ese momento?
- ¿Da los gramos por filamento? ¿Separa la purga del resto?
- ¿Tiene cada trabajo un identificador que no se repita? Hace falta para no descontarlo dos veces.

Si la impresora no diera algún dato, una alternativa es leer los archivos 3MF del laminador, que la especificación también contempla.

Con las respuestas se elige la solución y se registra en `Arquitectura.md`. La lectura irá en `backend/app/connectors/`, junto a `json_file.py`, y entregará objetos `ImportedJob`. El resto de la aplicación no debería cambiar.

**Seguridad:** la IP, el número de serie y el código de acceso se escriben solo en tu ordenador. Nunca en el chat, en el código ni en Git.

## Después: un único programa
FastAPI servirá la interfaz ya compilada y PyInstaller lo reunirá todo en un programa. Está explicado en la decisión 19 de `Arquitectura.md`.

## Dónde está cada cosa
- **Reglas de stock:** `backend/app/db/ledger.py`. Es el único archivo que cambia gramos.
- **Rutas:** `backend/app/api/`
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
