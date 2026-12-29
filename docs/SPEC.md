# Bambu Tracker — Especificación del MVP

## 1. Objetivo
Aplicación web local para monitorizar el consumo de filamento en una impresora **Bambu Lab P2S** (con modelo de datos ya preparado para múltiples impresoras en el futuro), gestionar el inventario de bobinas y descontar automáticamente el gasto de impresión y desecho/purga del historial de trabajos.

## 2. Alcance del MVP (v1)
- **Impresoras:**
  - Configurar una impresora (ej. `P2S`, nombre, modo de conexión, estado).
  - Dejar `printer_id` en todas las tablas relevantes para soportar multi-impresora en v2 sin rehacer la base de datos.
- **Inventario de bobinas (stock):**
  - Alta, edición, consulta, archivado y eliminación de bobinas.
  - El usuario puede cambiar su inventario en cualquier momento: corregir gramos, eliminar una bobina (por ejemplo, si la tira) o eliminar trabajos.
  - Campos mínimos: material (PLA, PETG, ABS, etc.), color (nombre + HEX), marca, tienda, fecha de compra, precio de compra, gramos iniciales, gramos restantes y estado.
- **Conexión e historial de impresiones:**
  - Conector aislado (`PrinterConnector`) que permita:
    1. Importar/leer historial de impresiones (con soporte inicial para *fixtures*/JSON/3MF y adaptador de P2S).
    2. Ver lista de trabajos (nombre, fecha, estado, impresora, consumo total).
- **Desglose y descuento de consumo:**
  - Registrar por trabajo y bobina: `print_grams`, `purge_grams` y `waste_grams`.
    - `print_grams`: material de la pieza, incluidos los soportes.
    - `purge_grams`: material expulsado al cambiar de filamento, incluida la torre de purga.
    - `waste_grams`: cualquier otro desecho (por ejemplo, restos de una impresión fallida).
  - Un trabajo importado queda **pendiente** hasta confirmar qué bobina usó cada filamento; solo entonces se descuenta.
  - Descontar del stock mediante un libro mayor (`stock_ledger`). La clave `(printer_id, external_job_id)` es única en la tabla de **trabajos**, no en el *ledger*: un trabajo multicolor genera varios movimientos, uno por bobina.
  - Permitir ajuste manual o reversión de un trabajo si el dato de purga/desecho no llega exacto desde la impresora.
- **Interfaz visual:**
  - Dashboard limpio, moderno y animado (tarjetas de impresora, barras/indicadores de bobinas, desglose visual de gasto vs. desecho).

## 3. No-objetivos del MVP (fuera de alcance en v1)
- Pantallas completas de gestión multi-impresora y colas compartidas.
- Control remoto de impresión (iniciar/cancelar/pausar trabajos).
- Notificaciones push externas o automatizaciones complejas.
- Autenticación multiusuario en la nube.

## 4. Reglas de negocio y auditoría
- Nunca restar `remaining_grams` directamente en la tabla de bobinas sin insertar un movimiento en `stock_ledger`.
- Todo el stock sale de los movimientos: los gramos iniciales también son uno. Un movimiento no se modifica ni se borra.
- Eliminar una bobina o un trabajo lo oculta de la aplicación, pero conserva sus movimientos. Al eliminar un trabajo descontado, el usuario elige si los gramos vuelven a las bobinas.
- Reimportar un trabajo eliminado lo recupera. Si seguía descontado, no se descuenta otra vez.
- Una bobina nunca queda en negativo. Si no tiene gramos suficientes, no se descuenta nada y el usuario elige: añadir la bobina con la que continuó la impresión o corregir los gramos de la primera.
- Si un filamento usa varias bobinas, se vacían en el orden indicado y cada una tiene su movimiento.
- Un trabajo revertido se puede volver a descontar, por ejemplo con otra bobina, pero solo si el usuario lo confirma.
- Rechazar consumos negativos en cálculos base; los ajustes o reversiones se representan como movimientos explícitos en el *ledger*.
- Si un trabajo se reimporta con el mismo `(printer_id, external_job_id)`, no debe duplicar el descuento, tampoco si el trabajo se había revertido.

## 5. Criterios de aceptación del MVP
- Puedo crear una bobina de 1000 g y verla en el stock con su precio, fecha, tienda y color.
- Al registrar un trabajo (ej. 100 g negro + 5 g desecho negro; 50 g rojo + 7 g desecho rojo), el stock queda en 895 g y 943 g, y aparece el asiento en `stock_ledger`.
- Reenviar el mismo trabajo no vuelve a descontar.
- Puedo corregir/revertir el consumo de un trabajo y el stock + *ledger* reflejan el cambio.
- Pasan lint, comprobación de tipos, tests unitarios/integración y build.
