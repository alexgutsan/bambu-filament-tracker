import type { ComponentProps } from "react";
import type { Spool } from "../api";
import { formatGrams } from "../format";
import { t } from "../language";

// Acepta todo lo que acepta un <select> normal, más las bobinas que ofrece.
type SpoolSelectProps = ComponentProps<"select"> & {
  spools: Spool[];
  /** Texto mientras no se ha elegido ninguna. */
  placeholder?: string;
};

/** Lista desplegable para elegir una bobina, con lo que le queda. */
export function SpoolSelect({
  spools,
  placeholder = t("Elige una bobina", "Choose a spool"),
  ...select
}: SpoolSelectProps) {
  return (
    <select
      {...select}
      className="h-11 w-full rounded-xl border border-borde bg-fondo px-3 text-base"
    >
      <option value="">{placeholder}</option>
      {spools.map((spool) => (
        <option key={spool.id} value={spool.id}>
          {spool.material} {spool.color_name}, {spool.brand} (
          {t(
            `quedan ${formatGrams(spool.remaining_grams)}`,
            `${formatGrams(spool.remaining_grams)} left`,
          )}
          )
        </option>
      ))}
    </select>
  );
}
