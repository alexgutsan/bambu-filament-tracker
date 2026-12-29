---
paths:
  - "backend/**"
  - "frontend/**"
---
# Arquitectura (SOLID y DRY pragmático)

- **Separación de capas:**
  - `backend/app/connectors/`: comunicación con impresora o importadores (nunca lógica de stock).
  - `backend/app/domain/`: cálculos de consumo, validación y reglas de idempotencia (sin depender de FastAPI, la base de datos ni la red).
  - `backend/app/db/`: esquema, migraciones y repositorios/ledger.
  - `backend/app/api/`: rutas; validan la petición y llaman a `db/` o al dominio. `main.py` solo las reúne.
  - `frontend/src/`: interfaz (nunca calcula ni descuenta stock). Solo `api.ts` se comunica con el servidor.
  - Las carpetas se crean cuando hacen falta, no antes.
- **Responsabilidad única:** cada función o módulo tiene un motivo claro de cambio.
- **DRY con criterio:** extrae utilidad compartida solo cuando haya regla repetida en 2+ sitios; evita abstracciones vacías en el MVP.
- **Inversión de dependencias:** los servicios de dominio reciben interfaces/repositorios para poder testearse sin impresora real.