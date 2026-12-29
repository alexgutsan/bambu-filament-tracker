import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

export default defineConfig([
  // Reglas oficiales de Next: rendimiento, accesibilidad, React y TypeScript.
  ...nextVitals,
  ...nextTs,
  // Archivos generados: no los escribimos nosotros, así que no se revisan.
  globalIgnores([".next/**", "out/**", "build/**", "next-env.d.ts"]),
]);
