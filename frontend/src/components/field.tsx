import type { ComponentProps } from "react";

// Acepta todo lo que acepta un <input> normal, más una etiqueta.
type FieldProps = ComponentProps<"input"> & { label: string; hint?: string };

/** Campo de formulario con su etiqueta. */
export function Field({ label, hint, className = "", ...input }: FieldProps) {
  return (
    <label className={`grid content-start gap-1 text-sm ${className}`}>
      <span className="font-medium">{label}</span>
      {/* Las clases "file:" son para el botón de los campos de archivo. */}
      <input
        {...input}
        className="h-11 w-full rounded-xl border border-borde bg-fondo px-3 text-base file:mr-3 file:h-full file:font-semibold file:text-acento"
      />
      {hint && <span className="text-texto-suave">{hint}</span>}
    </label>
  );
}
