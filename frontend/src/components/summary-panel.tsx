import { motion } from "motion/react";
import type { Summary } from "../api";
import {
  formatDuration,
  formatGrams,
  formatJobs,
  formatPrice,
  formatShare,
  formatSpools,
} from "../format";
import { AnimatedGrams } from "./animated-grams";
import { t } from "../language";

/** Resumen: cuánto filamento queda y cuánto se ha gastado. */
export function SummaryPanel({ summary }: { summary: Summary }) {
  return (
    <section
      aria-label={t("Resumen", "Summary")}
      className="flex flex-col justify-between gap-8 rounded-3xl bg-destacado p-6 text-destacado-texto shadow-xl shadow-hueco/15 sm:p-8"
    >
      <Gauge
        share={Number(summary.remaining_grams) / Number(summary.initial_grams)}
      />
      <div>
        <h3>{t("Te quedan", "You have left")}</h3>
        <p className="text-5xl font-extrabold tracking-tight whitespace-nowrap">
          <AnimatedGrams value={summary.remaining_grams} />
        </p>
        <p className="mt-1 text-sm opacity-85">
          {t("en", "on")} {formatSpools(summary.spool_count)}
        </p>
      </div>
      <div className="grid gap-3 border-t border-white/15 pt-5">
        {summary.print_minutes > 0 && (
          <p>
            {t("Has impreso durante", "You have printed for")}{" "}
            <strong className="whitespace-nowrap">
              {formatDuration(summary.print_minutes)}
            </strong>
            .
          </p>
        )}
        {summary.job_count === 0 ? (
          <p>
            {t(
              "Todavía no has gastado nada.",
              "You have not used any filament yet.",
            )}
          </p>
        ) : (
          <p>
            {t("Has gastado", "You have used")}{" "}
            <strong className="whitespace-nowrap">
              {formatGrams(summary.total_grams)}
            </strong>{" "}
            {t("en", "in")} {formatJobs(summary.job_count)}.
          </p>
        )}
        <div className="text-sm opacity-75">
          {summary.job_count > 0 && summary.money_spent !== null && (
            <p>
              {t(
                `Unos ${formatPrice(summary.money_spent)} de filamento gastado`,
                `About ${formatPrice(summary.money_spent)} of filament used`,
              )}
            </p>
          )}
          {summary.spools_price !== null && (
            <p>
              {formatPrice(summary.spools_price)}{" "}
              {t("en bobinas compradas", "spent on spools")}
            </p>
          )}
        </div>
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
