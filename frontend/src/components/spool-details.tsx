import { animate, useMotionValue, useReducedMotion } from "motion/react";
import { Fragment, useEffect, useState } from "react";
import { api, type Spool } from "../api";
import { formatDay, formatGrams, formatJobs, formatPrice } from "../format";
import { buttonStyles } from "../styles";
import { AnimatedGrams } from "./animated-grams";
import { CorrectionForm } from "./correction-form";
import { DeleteSpoolForm } from "./delete-spool-form";
import { Dialog } from "./dialog";
import { HistoryDialog } from "./history-dialog";
import { Spool3D } from "./spool-3d";
import { SpoolForm } from "./spool-form";
import { t } from "../language";

type SpoolDetailsProps = {
  spool: Spool;
  /** Todas las bobinas de ese color, incluida esta. */
  sameColor: Spool[];
  onSelect: (spool: Spool) => void;
  onClose: () => void;
  onChange: () => Promise<void>;
};

/** Ficha de una bobina, con sus datos y acciones. */
export function SpoolDetails({
  spool,
  sameColor,
  onSelect,
  onClose,
  onChange,
}: SpoolDetailsProps) {
  // Qué ventana está abierta; null si no hay ninguna.
  const [open, setOpen] = useState<
    "edit" | "correct" | "history" | "delete" | null
  >(null);
  const [error, setError] = useState("");
  const close = () => setOpen(null);

  // Al abrirse la ficha, la bobina entra rodando y da una vuelta completa.
  const reducedMotion = useReducedMotion();
  const roll = useMotionValue(reducedMotion ? 0 : -360);
  useEffect(() => {
    const animation = animate(roll, 0, {
      type: "spring",
      stiffness: 45,
      damping: 13,
    });
    return () => animation.stop();
  }, [roll]);

  async function toggleArchived() {
    setError("");
    try {
      await api.setArchived(spool.id, !spool.is_archived);
      await onChange();
      onClose(); // La bobina ha cambiado de lista.
    } catch (problem) {
      setError((problem as Error).message);
    }
  }

  // Datos de la compra: [nombre, valor]. Los que no se han escrito no salen.
  const facts = [
    [t("Marca", "Brand"), spool.brand],
    [t("Precio", "Price"), spool.price && formatPrice(spool.price)],
    [t("Tienda", "Store"), spool.store],
    [
      t("Comprada", "Purchased"),
      spool.purchase_date && formatDay(spool.purchase_date),
    ],
  ].filter(([, value]) => value);

  return (
    <Dialog
      title={`${spool.material.toUpperCase()} ${spool.color_name}`}
      onClose={onClose}
    >
      {sameColor.length > 1 && (
        <div className="mt-4">
          <p className="text-sm text-texto-suave">
            {t(
              `Tienes ${sameColor.length} bobinas de este color. Elige una:`,
              `You have ${sameColor.length} spools of this color. Choose one:`,
            )}
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {sameColor.map((other) => (
              <button
                key={other.id}
                onClick={() => onSelect(other)}
                aria-pressed={other.id === spool.id}
                className="cursor-pointer rounded-2xl border-2 border-borde px-3 py-1.5 text-left text-sm transition-colors hover:border-acento aria-pressed:border-acento aria-pressed:bg-arena"
              >
                <span className="block font-semibold">{other.brand}</span>
                <span className="block text-texto-suave tabular-nums">
                  {formatGrams(other.remaining_grams)}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
      <div className="mt-5 flex flex-col items-center gap-6 sm:flex-row">
        <Spool3D
          size={190}
          color={spool.color_hex}
          level={Number(spool.remaining_grams) / Number(spool.initial_grams)}
          roll={roll}
        />
        <div className="min-w-0 text-center sm:text-left">
          <p className="text-4xl font-extrabold tracking-tight">
            <AnimatedGrams value={spool.remaining_grams} />
          </p>
          <p className="text-texto-suave">
            {t("de", "of")} {formatGrams(spool.initial_grams)}
          </p>
          <p className="mt-3 font-semibold">
            {spool.job_count > 0
              ? `${t("Usada en", "Used in")} ${formatJobs(spool.job_count)}`
              : t("Sin trabajos todavía", "No jobs yet")}
          </p>
          <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-left text-sm">
            {facts.map(([name, value]) => (
              <Fragment key={name}>
                <dt className="text-texto-suave">{name}</dt>
                <dd className="min-w-0 break-words">{value}</dd>
              </Fragment>
            ))}
          </dl>
        </div>
      </div>

      {error && (
        <p role="alert" className="mt-3 text-error">
          {error}
        </p>
      )}

      <div className="mt-7 flex flex-wrap gap-2">
        {!spool.is_archived && (
          <>
            <button
              onClick={() => setOpen("correct")}
              className={buttonStyles.primary}
            >
              {t("Corregir gramos", "Correct grams")}
            </button>
            <button
              onClick={() => setOpen("edit")}
              className={buttonStyles.secondary}
            >
              {t("Editar", "Edit")}
            </button>
          </>
        )}
        <button
          onClick={() => setOpen("history")}
          className={buttonStyles.secondary}
        >
          {t("Historial", "History")}
        </button>
        <button onClick={toggleArchived} className={buttonStyles.secondary}>
          {spool.is_archived
            ? t("Recuperar", "Unarchive")
            : t("Archivar", "Archive")}
        </button>
        <button
          onClick={() => setOpen("delete")}
          className={buttonStyles.secondaryDanger}
        >
          {t("Eliminar", "Delete")}
        </button>
      </div>

      {open === "edit" && (
        <SpoolForm spool={spool} onClose={close} onSaved={onChange} />
      )}
      {open === "correct" && (
        <CorrectionForm spool={spool} onClose={close} onSaved={onChange} />
      )}
      {open === "delete" && (
        <DeleteSpoolForm spool={spool} onClose={close} onSaved={onChange} />
      )}
      {open === "history" && <HistoryDialog spool={spool} onClose={close} />}
      <div className="mt-6 flex justify-end">
        <button onClick={onClose} className={buttonStyles.text}>
          {t("Cerrar", "Close")}
        </button>
      </div>
    </Dialog>
  );
}
