import { motion } from "motion/react";
import type { Summary } from "../api";
import { formatGrams, formatJobs, formatShare } from "../format";
import { usageKinds } from "../usage-kinds";
import { AnimatedGrams } from "./animated-grams";
import { cardStyle } from "../styles";
import { UsageBar } from "./usage-bar";

/** Resumen: cuánto filamento queda y en qué se ha ido el gastado. */
export function SummaryPanel({ summary }: { summary: Summary }) {
  const total = Number(summary.total_grams);

  return (
    <section
      aria-label="Resumen"
      className="mt-8 mb-5 grid gap-5 md:grid-cols-[20rem_1fr]"
    >
      <div className="flex flex-col justify-between gap-8 rounded-3xl bg-destacado p-6 text-destacado-texto shadow-xl shadow-hueco/15 sm:p-8">
        <Gauge
          share={
            Number(summary.remaining_grams) / Number(summary.initial_grams)
          }
        />
        <div>
          <h3>Te quedan</h3>
          <p className="text-5xl font-extrabold tracking-tight whitespace-nowrap">
            <AnimatedGrams value={summary.remaining_grams} />
          </p>
          <p className="mt-1 text-sm opacity-85">
            {summary.spool_count === 1
              ? "en 1 bobina"
              : `en ${summary.spool_count} bobinas`}
          </p>
        </div>
      </div>

      <div
        className={`${cardStyle} flex min-w-0 flex-col justify-between gap-6 p-6 sm:p-8`}
      >
        <h3 className="text-2xl font-bold">En qué se ha gastado</h3>
        {total === 0 ? (
          <p>Aquí verás el reparto cuando descuentes tu primer trabajo.</p>
        ) : (
          <>
            <p className="text-4xl font-extrabold tracking-tight">
              {formatGrams(summary.total_grams)} en{" "}
              {formatJobs(summary.job_count)}
            </p>
            <UsageBar usage={summary} tall />
            {/* Leyenda con los valores: el color nunca es la única pista. */}
            <dl className="grid gap-3 sm:grid-cols-3">
              {usageKinds.map((kind) => (
                <div key={kind.key} className="rounded-2xl bg-fondo p-4">
                  <dt className="flex items-center gap-2 text-sm text-texto-suave">
                    <span className={`size-2.5 rounded-full ${kind.color}`} />
                    {kind.label}
                  </dt>
                  <dd className="text-lg font-semibold">
                    {formatGrams(summary[kind.key])}{" "}
                    <span className="font-normal text-texto-suave">
                      ({formatShare(Number(summary[kind.key]) / total)})
                    </span>
                  </dd>
                </div>
              ))}
            </dl>
          </>
        )}
      </div>
    </section>
  );
}

/** Medidor circular: qué parte queda del filamento que había al empezar. */
function Gauge({ share }: { share: number }) {
  // Sin bobinas la división no es un número; tras una corrección puede pasar
  // de 1. En los dos casos se deja entre 0 y 1.
  const value = Math.min(Math.max(share || 0, 0), 1);

  return (
    <div className="relative size-28">
      <svg
        aria-hidden="true"
        viewBox="0 0 100 100"
        className="size-full -rotate-90 fill-none stroke-10"
        strokeLinecap="round"
      >
        <circle cx="50" cy="50" r="44" className="stroke-white/15" />
        {value > 0 && (
          <motion.circle
            cx="50"
            cy="50"
            r="44"
            className="stroke-[#e2cdaf]"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: value }}
            transition={{ duration: 1.1, ease: "easeOut" }}
          />
        )}
      </svg>
      <p className="absolute inset-0 grid place-items-center text-xl font-bold">
        {formatShare(value)}
      </p>
    </div>
  );
}
