import { motion } from "motion/react";
import type { ColorUse } from "../api";
import { formatGrams, formatJobs } from "../format";
import { cardStyle } from "../styles";
import { Spool3D } from "./spool-3d";

// Escalones del podio. "order" coloca al primero en el centro sin cambiar el
// orden real de la lista, que es el que leen los lectores de pantalla.
const steps = [
  { order: "order-2", height: 150, spool: 132 },
  { order: "order-1", height: 104, spool: 108 },
  { order: "order-3", height: 68, spool: 108 },
];

const colorName = (color: ColorUse) =>
  `${color.material.toUpperCase()} ${color.color_name}`;

/** Ranking de los colores usados en más trabajos. Python lo envía ordenado. */
export function ColorRanking({ colors }: { colors: ColorUse[] }) {
  const podium = colors.slice(0, 3);
  const others = colors.slice(3);

  return (
    <section
      aria-label="Colores más usados"
      className={`${cardStyle} overflow-hidden p-6 sm:p-8`}
    >
      <h3 className="text-2xl font-bold">Tus colores más usados</h3>
      {colors.length === 0 ? (
        <p className="mt-2">
          Aquí verás el ranking cuando descuentes tu primer trabajo.
        </p>
      ) : (
        <>
          <ol className="mx-auto mt-8 flex max-w-2xl items-end justify-center border-b-4 border-madera-oscura">
            {podium.map((color, index) => (
              <PodiumStep key={colorName(color)} color={color} index={index} />
            ))}
          </ol>
          {others.length > 0 && (
            // start: la numeración continúa después del podio.
            <ol
              start={4}
              className="mx-auto mt-6 max-w-2xl divide-y divide-borde"
            >
              {others.map((color, index) => (
                <li
                  key={colorName(color)}
                  className="flex items-center gap-4 py-2.5"
                >
                  <span className="w-6 text-center font-bold text-texto-suave tabular-nums">
                    {index + 4}
                  </span>
                  <Spool3D size={44} color={color.color_hex} level={0.85} />
                  <span className="min-w-0 flex-1 font-semibold break-words">
                    {colorName(color)}
                  </span>
                  <Usage color={color} />
                </li>
              ))}
            </ol>
          )}
        </>
      )}
    </section>
  );
}

function Usage({ color }: { color: ColorUse }) {
  return (
    <span className="text-right text-sm leading-tight tabular-nums">
      <span className="block font-semibold">{formatJobs(color.job_count)}</span>
      <span className="block text-texto-suave">
        {formatGrams(color.total_grams)}
      </span>
    </span>
  );
}

/** Un puesto del podio: la bobina cae encima cuando el escalón ha subido. */
function PodiumStep({ color, index }: { color: ColorUse; index: number }) {
  const step = steps[index];

  return (
    <li className={`flex w-1/3 min-w-0 flex-col items-center ${step.order}`}>
      <p className="w-full px-1 pb-3 text-center text-sm leading-tight sm:text-base">
        <span className="block font-bold break-words">{colorName(color)}</span>
        <span className="block font-semibold text-acento">
          {formatJobs(color.job_count)}
        </span>
        <span className="block text-sm text-texto-suave tabular-nums">
          {formatGrams(color.total_grams)}
        </span>
      </p>
      <motion.div
        className="relative z-1 -mb-1 max-sm:[zoom:0.72]"
        initial={{ opacity: 0, y: -50 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{
          type: "spring",
          stiffness: 220,
          damping: 15,
          delay: 0.45 + index * 0.12,
        }}
      >
        <Spool3D size={step.spool} color={color.color_hex} level={0.9} />
      </motion.div>
      <motion.div
        className="w-full overflow-hidden rounded-t-lg border-x border-t-8 border-x-madera-oscura/40 border-t-madera-clara bg-madera text-center text-4xl font-extrabold"
        initial={{ height: 0 }}
        animate={{ height: step.height }}
        transition={{ duration: 0.6, ease: "easeOut", delay: index * 0.08 }}
      >
        <span className="block pt-2">{index + 1}</span>
      </motion.div>
    </li>
  );
}
