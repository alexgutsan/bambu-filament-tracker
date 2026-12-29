---
paths:
  - "src/**"
  - "tests/**"
---
# Arquitectura (SOLID y DRY pragmático)

- **Separación de capas:**
  - `src/connectors/`: comunicación con impresora o importadores (nunca lógica de stock).
  - `src/domain/`: cálculos de consumo, validación y reglas de idempotencia (sin depender de React ni de red).
  - `src/db/`: esquema, migraciones y repositorios/ledger.
  - `src/app/` y `src/components/`: UI y rutas.
- **Responsabilidad única:** cada función o módulo tiene un motivo claro de cambio.
- **DRY con criterio:** extrae utilidad compartida solo cuando haya regla repetida en 2+ sitios; evita abstracciones vacías en el MVP.
- **Inversión de dependencias:** los servicios de dominio reciben interfaces/repositorios para poder testearse sin impresora real.