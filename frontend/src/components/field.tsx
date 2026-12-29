import type { ComponentProps } from "react";

// Acepta todo lo que acepta un <input> normal, más una etiqueta.
type FieldProps = ComponentProps<"input"> & { label: string; hint?: string };

/** Campo de formulario con su etiqueta. */
export function Field({ label, hint, className = "", ...input }: FieldProps) {
  return (
    <label className={`grid content-start gap-1 text-sm ${className}`}>
      <span className="font-medium">{label}</span>
      <input
        {...input}
        className="h-10 w-full rounded-lg border border-borde bg-fondo px-3 text-base"
      />
      {hint && <span className="text-texto-suave">{hint}</span>}
    </label>
  );
}
