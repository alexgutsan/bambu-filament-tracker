# Bambu Tracker — Especificación del MVP

## 1. Objetivo
Aplicación web local para monitorizar el consumo de filamento en una impresora **Bambu Lab P2S** (con modelo de datos ya preparado para múltiples impresoras en el futuro), gestionar el inventario de bobinas y descontar automáticamente el gasto del historial de trabajos.

## 2. Alcance del MVP (v1)
- **Impresoras:**
  - Configurar una impresora (ej. `P2S`, nombre y modelo).
  - Dejar `printer_id` en todas las tablas relevantes para soportar multi-impresora en v2 sin rehacer la base de datos.
- **Inventario de bobinas (stock):**
  - Alta, edición, consulta, archivado y eliminación de bobinas.
  - El usuario puede cambiar su inventario en cualquier momento: corregir gramos, eliminar una bobina (por ejemplo, si la tira) o eliminar trabajos.
  - Campos mínimos: material (PLA, PETG, ABS, etc.), color (nombre + HEX), marca, tienda, fecha de compra, precio de compra, gramos iniciales, gramos restantes y estado.
- **Conexión e historial de impresiones:**
  - Conector aislado (`PrinterConnector`) que permita:
    1. Traer el historial de impresiones de la nube de Bambu Lab.
    2. Añadir a mano un trabajo que no esté en ese historial. Se elige la bobina y se descuenta al guardar.
    3. Ver lista de trabajos (nombre, fecha, duración, estado, impresora, consumo total y coste aproximado).
    4. Agrupar trabajos que forman un mismo conjunto y ver la suma de su consumo, coste y tiempo. Es informativo: no cambia el stock.
    5. Indicar cuántas veces se imprimió un trabajo, porque Bambu Lab no siempre envía las repeticiones. Multiplica su consumo, coste y tiempo.
- **Desglose y descuento de consumo:**
  - Registrar por trabajo y filamento un solo dato de gramos: todo lo que sale de la bobina, purga incluida.
  - Un trabajo anterior al inventario se puede marcar como **ya contado**: no descuenta, pero cuenta en las estadísticas.
  - Un trabajo importado queda **pendiente** hasta confirmar qué bobina usó cada filamento; solo entonces se descuenta.
  - Descontar del stock mediante un libro mayor (`stock_ledger`). La clave `(printer_id, external_job_id)` es única en la tabla de **trabajos**, no en el *ledger*: un trabajo multicolor genera varios movimientos, uno por bobina.
  - Permitir ajuste manual o reversión de un trabajo si los gramos no llegan exactos, por ejemplo en una impresión fallida.
- **Revisiones de la impresora:**
  - Avisar dentro de la aplicación de cuándo toca cada revisión recomendada por Bambu Lab, con los pasos y el enlace a la guía oficial.
  - Marcar una revisión como hecha, con su fecha, ver su historial y borrar una fecha puesta por error.
  - El primer día con la impresora es obligatorio: desde ahí cuentan las revisiones que nunca se han hecho.
- **Copia de seguridad:**
  - Guardar todos los datos en un archivo y restaurarlos, también en otro ordenador. No incluye el acceso a Bambu Lab.
- **Interfaz visual:**
  - Dashboard limpio, moderno y animado (tarjetas de impresora, barras/indicadores de bobinas).

## 3. No-objetivos del MVP (fuera de alcance en v1)
- Pantallas completas de gestión multi-impresora y colas compartidas.
- Control remoto de impresión (iniciar/cancelar/pausar trabajos).
- Notificaciones push externas o automatizaciones complejas.
- Autenticación multiusuario en la nube.

## 4. Reglas de negocio y auditoría
- Nunca restar `remaining_grams` directamente en la tabla de bobinas sin insertar un movimiento en `stock_ledger`.
- Todo el stock sale de los movimientos: los gramos iniciales también son uno. Un movimiento no se modifica ni se borra.
- Eliminar una bobina o un trabajo lo oculta de la aplicación, pero conserva sus movimientos. Al eliminar un trabajo descontado, el usuario elige si los gramos vuelven a las bobinas.
- Un trabajo eliminado no vuelve a aparecer al traer el historial.
- Una bobina nunca queda en negativo. Si no tiene gramos suficientes, no se descuenta nada y el usuario elige: añadir la bobina con la que continuó la impresión o corregir los gramos de la primera.
- Si un filamento usa varias bobinas, se vacían en el orden indicado y cada una tiene su movimiento.
- Un trabajo revertido se puede volver a descontar, por ejemplo con otra bobina, pero solo si el usuario lo confirma.
- Rechazar consumos negativos en cálculos base; los ajustes o reversiones se representan como movimientos explícitos en el *ledger*.
- Si un trabajo se reimporta con el mismo `(printer_id, external_job_id)`, no debe duplicar el descuento, tampoco si el trabajo se había revertido.

## 5. Criterios de aceptación del MVP
- Puedo crear una bobina de 1000 g y verla en el stock con su precio, fecha, tienda y color.
- Al registrar un trabajo (ej. 105 g negro y 57 g rojo), el stock queda en 895 g y 943 g, y aparece el asiento en `stock_ledger`.
- Reenviar el mismo trabajo no vuelve a descontar.
- Puedo corregir/revertir el consumo de un trabajo y el stock + *ledger* reflejan el cambio.
- Pasan lint, comprobación de tipos, tests unitarios/integración y build.
