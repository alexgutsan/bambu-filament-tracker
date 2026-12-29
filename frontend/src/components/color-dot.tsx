/** Muestra redonda del color de un filamento. Gris si no se conoce. */
export function ColorDot({ color }: { color: string | null }) {
  return (
    // El borde permite ver los colores parecidos al fondo, como el blanco.
    <span
      aria-hidden="true"
      className="inline-block size-4 shrink-0 rounded-full border border-hueco/25"
      style={{ backgroundColor: color ?? "var(--carrete-borde)" }}
    />
  );
}
