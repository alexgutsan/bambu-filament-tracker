---
name: verify-change
description: Verificación obligatoria antes de dar una tarea por cerrada.
---
# Harness de verificación

1. Revisa qué archivos se han creado o modificado y confirma que encajan con el alcance de `docs/SPEC.md`.
2. Ejecuta formateo/lint/tipos (si ya están configurados).
3. Ejecuta tests unitarios y de integración.
4. Comprueba el build de producción.
5. Entrega un resumen con: cambios realizados, pruebas ejecutadas, riesgos/supuestos y qué quedó sin probar.