import { motion } from "motion/react";
import type { ColorUse } from "../api";
import { formatGrams, formatJobs } from "../format";
import { cardStyle } from "../styles";
import { Spool3D } from "./spool-3d";
import { t } from "../language";

// Escalones del podio. "order" coloca al primero en el centro sin cambiar el
// orden real de la lista, que es el que leen los lectores de pantalla.
const steps = [
  { order: "order-2", height: 150, spool: 132 },
  { order: "order-1", height: 104, spool: 108 },
  { order: "order-3", height: 68, spool: 108 },
];

const colorName = (color: ColorUse) =>
  `${color.material.toUpperCase()} ${color.color_name}`;

type Order = "jobs" | "grams";

/** Los dos rankings, uno al lado del otro: por trabajos y por gramos. */
export function ColorRankings({ colors }: { colors: ColorUse[] }) {
  // Python los envía ordenados por trabajos; para el otro basta con reordenar.
  const byGrams = colors.toSorted(
    (a, b) => Number(b.total_grams) - Number(a.total_grams),
  );
  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <ColorRanking
        title={t("Colores más usados", "Most used colors")}
        order="jobs"
        colors={colors}
      />
      <ColorRanking
        title={t("Colores más gastados", "Colors by filament used")}
        order="grams"
        colors={byGrams}
      />
    </div>
  );
}

type ColorRankingProps = { title: string; order: Order; colors: ColorUse[] };

/** Un ranking: podio con los tres primeros y lista con los demás. */
function ColorRanking({ title, order, colors }: ColorRankingProps) {
  const podium = colors.slice(0, 3);
  const others = colors.slice(3);

  return (
    <section
      aria-label={title}
      className={`${cardStyle} min-w-0 overflow-hidden p-6 sm:p-8`}
    >
      <h3 className="text-2xl font-bold">{title}</h3>
      {colors.length === 0 ? (
        <p className="mt-2">
          {t(
            "Aquí verás el ranking cuando descuentes tu primer trabajo.",
            "The ranking will appear here once you deduct your first job.",
          )}
        </p>
      ) : (
        <>
          <ol className="mx-auto mt-8 flex max-w-2xl items-end justify-center border-b-4 border-madera-oscura">
            {podium.map((color, index) => (
              <PodiumStep
                key={colorName(color)}
                color={color}
                index={index}
                order={order}
              />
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
                  <Usage color={color} order={order} />
                </li>
              ))}
            </ol>
          )}
        </>
      )}
    </section>
  );
}

/** Los dos datos de un color. Primero y destacado, el que ordena el ranking. */
function Usage({ color, order }: { color: ColorUse; order: Order }) {
  const jobs = formatJobs(color.job_count);
  const grams = formatGrams(color.total_grams);
  const [main, other] = order === "jobs" ? [jobs, grams] : [grams, jobs];

  return (
    <span className="block text-right text-sm leading-tight tabular-nums">
      <span className="block font-semibold text-acento">{main}</span>
      <span className="block text-texto-suave">{other}</span>
    </span>
  );
}

/** Un puesto del podio: la bobina cae encima cuando el escalón ha subido. */
function PodiumStep({
  color,
  index,
  order,
}: {
  color: ColorUse;
  index: number;
  order: Order;
}) {
  const step = steps[index];

  return (
    <li className={`flex w-1/3 min-w-0 flex-col items-center ${step.order}`}>
      <div className="w-full px-1 pb-3 text-center text-sm leading-tight *:text-center sm:text-base">
        <span className="block font-bold break-words">{colorName(color)}</span>
        <Usage color={color} order={order} />
      </div>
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
