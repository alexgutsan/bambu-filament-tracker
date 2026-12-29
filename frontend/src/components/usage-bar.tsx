import { motion } from "motion/react";
import { formatGrams, formatShare } from "../format";
import { usageKinds, type Breakdown } from "../usage-kinds";

type UsageBarProps = { usage: Breakdown; tall?: boolean };

/**
 * Barra que reparte un gasto entre impresión, purga y desecho. Al pasar el
 * ratón muestra cada valor; los números están siempre escritos cerca de ella.
 */
export function UsageBar({ usage, tall = false }: UsageBarProps) {
  const parts = usageKinds
    .map((kind) => ({ ...kind, grams: Number(usage[kind.key]) }))
    .filter((part) => part.grams > 0); // Lo que vale 0 no se dibuja.
  const total = parts.reduce((sum, part) => sum + part.grams, 0);
  if (total === 0) return null;

  function startsInFirstHalf(index: number) {
    const before = parts.slice(0, index);
    return before.reduce((sum, part) => sum + part.grams, 0) < total / 2;
  }

  return (
    // aria-hidden: un lector de pantalla ya lee los números escritos.
    <motion.div
      aria-hidden="true"
      className={`flex origin-left gap-0.5 ${tall ? "h-5" : "h-2"}`}
      initial={{ scaleX: 0 }}
      viewport={{ once: true }}
      whileInView={{ scaleX: 1 }}
      transition={{ duration: 0.6, ease: "easeOut" }}
    >
      {parts.map((part, index) => (
        // flexGrow reparte el ancho según los gramos. El área sensible al
        // ratón es más alta que la barra, para que sea fácil acertar.
        <div
          key={part.key}
          className="group relative min-w-1"
          style={{ flexGrow: part.grams, flexBasis: 0 }}
        >
          <div className="absolute inset-x-0 -inset-y-2" />
          <div
            className={`h-full group-first:rounded-l-full group-last:rounded-r-full ${part.color}`}
          />
          {/* La etiqueta crece hacia el centro, para no salirse de la página. */}
          <p
            className={`pointer-events-none absolute bottom-full z-10 mb-3 hidden rounded-lg bg-texto px-2.5 py-1.5 text-sm whitespace-nowrap text-fondo group-hover:block ${startsInFirstHalf(index) ? "left-0" : "right-0"}`}
          >
            {part.label}: {formatGrams(String(part.grams))} (
            {formatShare(part.grams / total)})
          </p>
        </div>
      ))}
    </motion.div>
  );
}
