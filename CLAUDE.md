# Bambu Tracker

## Qué es
MVP para monitorizar filamentos de una Bambu Lab P2S (modelo preparado para multi-impresora), inventario de bobinas y descuento auditable por historial de impresiones.

La especificación completa está en `docs/SPEC.md`: consúltala antes de planificar una funcionalidad.

Next.js genera `AGENTS.md`: antes de usar una API de Next.js, consulta la guía de la versión instalada, como indica ese archivo.

## Stack objetivo
- Next.js (App Router) + TypeScript + Tailwind CSS + Motion (antes Framer Motion)
- SQLite + Drizzle ORM
- Vitest (unitarios e integración), ESLint, Prettier

## Comandos
```bash
npm run dev           # arrancar en http://localhost:3000
npm run lint          # detectar errores
npm run typecheck     # comprobar tipos
npm run format        # dar formato al código
npm run build         # compilar para producción
```

## Reglas de oro
- Todo descuento de stock pasa por `stock_ledger` (nunca restar `remaining_grams` directo).
- Ingesta idempotente: `(printer_id, external_job_id)` es único en la tabla de trabajos.
- Separar `print_grams`, `purge_grams` y `waste_grams`.
- No guardar secretos ni credenciales en logs o código.

## Flujo de trabajo
- Explorar -> Planificar -> Implementar -> Verificar.
- Antes de dar por cerrado un cambio de código, usar la skill `verify-change`.
- Al tomar o cambiar una decisión técnica, registrarla en `Arquitectura.md`: para qué sirve, por qué, alternativas y trade-offs.
- No modificar migraciones ya aplicadas; crear una nueva.

## Forma de trabajar conmigo
- Es mi primer proyecto con Claude Code: explica qué se va a hacer, por qué y qué archivos se tocan.
- Avanza por pasos y espera mi OK antes de pasar al siguiente o de tomar una decisión técnica.
- Código simple y directo, sin capas innecesarias.
- Comentarios claros en español que expliquen qué hace cada bloque y por qué.
