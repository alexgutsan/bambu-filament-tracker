---
name: verify-change
description: Verificación obligatoria antes de dar una tarea por cerrada.
---
# Harness de verificación

1. Revisa qué archivos se han creado o modificado y confirma que encajan con el alcance de `docs/SPEC.md`.
2. Ejecuta lint y formato en `backend/` y `frontend/`, y tipos en `frontend/` (comandos en `CLAUDE.md`).
3. Ejecuta los tests unitarios y de integración de `backend/`.
4. Comprueba el build de producción de `frontend/`.
5. Si cambió `models.py`, comprueba que hay una migración nueva y que las anteriores no se han tocado.
6. Actualiza la documentación afectada: `docs/ESTADO.md`, `docs/SPEC.md`, `Arquitectura.md` (decisiones y mapa) y los dos README (`README.md`, en inglés, y `README.es.md`).
7. Si el cambio debe llegar al programa instalado, recuérdaselo al usuario: hay que cerrarlo y ejecutar `build_program.py --install`.
8. Entrega un resumen con: cambios realizados, pruebas ejecutadas, riesgos/supuestos y qué quedó sin probar.