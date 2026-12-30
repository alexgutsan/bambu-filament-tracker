import type { ColorToRestock } from "../api";
import { formatGrams, formatJobs } from "../format";
import { cardStyle } from "../styles";
import { Spool3D } from "./spool-3d";
import { t } from "../language";

/** Colores que conviene pedir. Python decide cuáles y en qué orden. */
export function RestockList({ colors }: { colors: ColorToRestock[] }) {
  return (
    <section
      aria-label={t("Para reponer", "Restock")}
      className={`${cardStyle} min-w-0 p-6 sm:p-8`}
    >
      <h3 className="text-2xl font-bold">{t("Para reponer", "Restock")}</h3>
      <p className="mt-1 text-texto-suave">
        {colors.length === 0
          ? t(
              "No te hace falta pedir nada por ahora.",
              "You do not need to order anything for now.",
            )
          : t(
              "Queda un cuarto de bobina o menos. Primero, los que más usas.",
              "A quarter of a spool or less left. The ones you use most come first.",
            )}
      </p>
      {colors.length > 0 && (
        <ul className="mt-5 grid gap-3 lg:grid-cols-2">
          {colors.map((color) => {
            const empty = Number(color.remaining_grams) === 0;
            const left = formatGrams(color.remaining_grams);
            return (
              <li
                key={color.color_key}
                className="flex items-center gap-4 rounded-2xl bg-fondo p-4"
              >
                <Spool3D
                  size={56}
                  color={color.color_hex}
                  level={empty ? 0 : 0.2}
                />
                <div className="min-w-0">
                  <p className="font-semibold break-words">
                    {color.material.toUpperCase()} {color.color_name}
                  </p>
                  <p className="text-sm font-semibold text-error">
                    {empty
                      ? t("Agotado", "Out of stock")
                      : t(`Quedan ${left}`, `${left} left`)}
                  </p>
                  <p className="text-sm text-texto-suave">
                    {formatJobs(color.job_count)}
                  </p>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
