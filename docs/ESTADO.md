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
Investigado el 2026-12-29 con la wiki de Bambu Lab y proyectos que ya leen estos datos. **Falta comprobarlo con la impresora real.**

| Pregunta | Respuesta |
|---|---|
| ¿Se puede leer su estado sin modo desarrollador? | Sí. Según Bambu Lab, los avisos de estado (MQTT) no necesitan autorización |
| ¿Guarda un historial en la red local? | No lo hemos encontrado: informa del trabajo actual o del último |
| ¿Da los gramos por filamento? | No en los avisos. Están en el archivo 3MF del trabajo (`slice_info.config`, campo `used_g`) |
| ¿Separa la purga? | No. `used_g` ya la incluye, junto con la torre: no hay que sumarla otra vez |
| ¿Identifica cada trabajo? | A medias: el identificador puede ser 0 en trabajos locales. Habría que combinarlo con el nombre y la hora de inicio |
| ¿Sabe cuánto gastó un trabajo fallido? | No. Solo se puede estimar con el progreso |

Para que la P2S deje leer el 3MF hay que ponerle una memoria USB y activar "Store Sent Files on External Storage".

Opciones:
1. **Red local (recomendada):** la aplicación escucha a la impresora y lee el 3MF. Sin cuenta ni nube, pero debe estar abierta mientras se imprime.
2. **Nube de Bambu Lab:** tiene historial, pero no es una vía oficial, puede dejar de funcionar y obliga a guardar el acceso a la cuenta.
3. **Importar el 3MF a mano:** muy fiable, pero hay que hacerlo en cada trabajo.

Lo primero es un programa de diagnóstico que solo lee, para ver qué entrega esta impresora. Después, la lectura irá en `backend/app/connectors/`, junto a `json_file.py`, y entregará objetos `ImportedJob`.

Fuentes: [wiki de Bambu Lab](https://wiki.bambulab.com/en/software/third-party-integration), [ha-bambulab](https://github.com/greghesp/ha-bambulab/blob/main/docs/setup.mdx), [prueba en una P2S](https://github.com/greghesp/ha-bambulab/pull/2200), [contenido del 3MF](https://github.com/Niko11111/FilaManBambuUsage/blob/main/docs/03_Bambu_Data_Sources.md).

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
