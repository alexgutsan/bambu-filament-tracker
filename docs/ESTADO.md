# Estado del proyecto

La aplicación está terminada y en uso. Este documento es el punto de partida para continuar. Última actualización: 2026-12-30.

## Para retomarlo
1. Para usar la aplicación, abre el programa desde el escritorio. Para probar cambios, `Abrir Bambu Tracker.bat`: usa otros datos.
2. Lee "Siguiente paso", más abajo.
3. En Claude Code, escribe: *"Lee `docs/ESTADO.md` y continuamos por el siguiente paso"*.

## Qué está hecho

| Parte | Estado |
|---|---|
| Base de datos, movimientos de stock y sus reglas | Hecho |
| Impresora: guardar nombre, modelo y primer día con ella | Hecho |
| Bobinas: crear, editar, corregir gramos, archivar, eliminar y ver su historial | Hecho |
| Trabajos: traer de Bambu Lab, añadir a mano, descontar, marcar como ya contados, ajustar, revertir y eliminar | Hecho |
| Coste aproximado y duración de cada trabajo | Hecho |
| Estadísticas: lo que queda, lo gastado en gramos y en dinero, lo pagado por las bobinas, las horas de impresión, qué reponer y rankings de colores | Hecho |
| Repeticiones: indicar a mano cuántas veces se imprimió un trabajo | Hecho |
| Grupos de trabajos que forman un mismo conjunto, con sus totales | Hecho |
| Bobinas repetidas agrupadas por color, con aviso cuando queda poco | Hecho |
| Recordatorios de las revisiones de la impresora, con su historial y enlaces a la guía oficial | Hecho |
| Interfaz en cuatro vistas, con un mueble por material | Hecho |
| Conexión con la nube de Bambu Lab | Hecho y probado con la cuenta real |
| Guardar y restaurar una copia de los datos | Hecho |
| Protección frente a otras webs y commits con credenciales | Hecho |
| Un único programa de Windows, con su ventana | Hecho |
| Aplicación, instrucciones y README en español y en inglés | Hecho |

Se cumplen los criterios de aceptación de `docs/SPEC.md`. El programa se probó sin Python ni Node.js, pero solo en este ordenador.

## Siguiente paso
No queda ninguno pendiente. Ideas, si hacen falta:
- Que alguien de habla inglesa revise los textos en inglés.
- Probar el programa en otro ordenador y en Windows 10.
- Comparar los gramos, colores y duraciones de algunos trabajos con los de Bambu Lab.
- Confirmar qué AMS tienes, para ajustar la revisión del desecante.
- Separar los trabajos por impresora, si algún día hay más de una.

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

## El programa de Windows
Está explicado en la decisión 19 de `Arquitectura.md`.

- **Instalado en:** `%LOCALAPPDATA%\Programs\Bambu Tracker`
- **Sus datos:** `%LOCALAPPDATA%\Bambu Tracker`. Aquí está el inventario bueno.
- **Tras cambiar el código:** cierra el programa y, desde `backend/`, ejecuta `.venv\Scripts\python build_program.py --install`.
- **Para compartirlo:** `dist/Bambu Tracker.zip`, que se genera con lo anterior. Lleva las instrucciones de `backend/LEEME.txt` y `backend/README.txt` (inglés).
- **Copias automáticas:** antes de actualizar la base de datos o de restaurar una copia, guarda lo anterior en la carpeta de datos (`antes-de-….db`, o `before-….db` en inglés).
- **Al desinstalarlo:** pulsa antes "Desconectar", para borrar el pase de Bambu Lab de Windows.

## Dónde está cada cosa
- **Reglas de stock:** `backend/app/db/ledger.py`. Es el único archivo que cambia gramos.
- **Protección frente a otras webs:** `backend/app/main.py`
- **Rutas:** `backend/app/api/`
- **Coste de los trabajos:** `backend/app/db/costs.py`
- **Copias de seguridad:** `backend/app/db/backup.py`
- **Ventana del programa y cómo se genera:** `backend/app/desktop.py` y `backend/build_program.py`
- **Revisiones de la impresora (plazos, pasos y enlaces):** `backend/app/domain/maintenance.py`
- **Idioma y cómo se escriben los textos:** `backend/app/language.py` y `frontend/src/language.ts`
- **Conexión con Bambu Lab:** `backend/app/connectors/bambu_cloud.py`
- **Vistas y piezas visuales:** `frontend/src/components/`
- **Colores y medidas de los muebles:** `frontend/src/index.css`
- **Datos de desarrollo:** `backend/data/bambu-tracker.db`. No está en Git. Los del programa van aparte: guarda una copia de vez en cuando, con el botón del pie de la aplicación.
- **Mapa completo de archivos:** `Arquitectura.md`

## Decisiones de diseño que mantener
- Muebles de madera, uno por material, con 4 o 5 bobinas por balda. PLA a la izquierda y los demás a la derecha.
- Tonos neutros en beige: el color lo ponen los filamentos.
- Animaciones, pero sin grandes zonas del color de la bobina ni listas que se recorran hacia los lados.

## Limitaciones conocidas
- Al abrir el programa en otro ordenador, Windows puede mostrar un aviso, porque no tiene una firma de pago.
- Si se repite una impresión desde Bambu Lab, puede no llegar como un trabajo nuevo: hay que indicar las veces a mano.
- Las revisiones se avisan solo al abrir la aplicación. Sus plazos se consultaron el 2026-12-29 mediante un buscador, porque la wiki no permite la lectura automática: conviene comprobarlos en los enlaces.
- La revisión del desecante sigue la guía del AMS 2 Pro. Falta confirmar qué AMS tienes.
- El dinero gastado, también el de cada trabajo, es aproximado: los trabajos sin bobina usan el precio medio de las que hay. Solo cuenta el filamento, no la luz ni el desgaste.
- Lo que ya está guardado, como los nombres de los filamentos o las notas del historial, se queda en el idioma en que se guardó.
- La interfaz no tiene tests automáticos, salvo uno que busca textos sin traducir: se comprobó con un recorrido en Chrome, en los dos idiomas. Las reglas de stock sí tienen tests en Python.
