---
paths:
  - "backend/**"
  - "frontend/**"
---
# Arquitectura (SOLID y DRY pragmático)

- **Separación de capas:**
  - `backend/app/connectors/`: conexión con la nube de Bambu Lab y almacén del pase de acceso (nunca lógica de stock).
  - `backend/app/domain/`: cálculos de consumo, validación y plazos de las revisiones (sin depender de FastAPI, la base de datos ni la red).
  - `backend/app/db/`: esquema, migraciones, movimientos de stock (`ledger.py`), costes y copias de seguridad.
  - `backend/app/api/`: rutas; validan la petición y llaman a `db/` o al dominio. `main.py` las reúne y rechaza las peticiones de otras webs.
  - `backend/app/frontend.py` y `desktop.py`: sirven la interfaz compilada y abren la ventana del programa (sin reglas de negocio).
  - `frontend/src/`: interfaz (nunca calcula ni descuenta stock). Solo `api.ts` se comunica con el servidor.
  - Las carpetas se crean cuando hacen falta, no antes.
- **Responsabilidad única:** cada función o módulo tiene un motivo claro de cambio.
- **DRY con criterio:** extrae utilidad compartida solo cuando haya regla repetida en 2+ sitios; evita abstracciones vacías.
- **Probar sin la cuenta real:** el dominio recibe datos ya leídos, y los tests cambian la nube y el almacén de credenciales por otros simulados.
