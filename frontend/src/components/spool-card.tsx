import { useState } from "react";
import { api, type Spool } from "../api";
import { formatDay, formatGrams, formatPrice } from "../format";
import { buttonStyles } from "../styles";
import { CorrectionForm } from "./correction-form";
import { DeleteSpoolForm } from "./delete-spool-form";
import { HistoryDialog } from "./history-dialog";
import { SpoolForm } from "./spool-form";
import { SpoolGraphic } from "./spool-graphic";

type SpoolCardProps = { spool: Spool; onChange: () => Promise<void> };

/** Tarjeta de una bobina con sus datos y acciones. */
export function SpoolCard({ spool, onChange }: SpoolCardProps) {
  // Qué ventana está abierta; null si no hay ninguna.
  const [open, setOpen] = useState<
    "edit" | "correct" | "history" | "delete" | null
  >(null);
  const [error, setError] = useState("");
  const close = () => setOpen(null);

  async function toggleArchived() {
    setError("");
    try {
      await api.setArchived(spool.id, !spool.is_archived);
      await onChange();
    } catch (problem) {
      setError((problem as Error).message);
    }
  }

  // Une los datos de compra que existan: "19,99 €, Tienda, 1 dic 2026".
  const purchase = [
    spool.price && formatPrice(spool.price),
    spool.store,
    spool.purchase_date && formatDay(spool.purchase_date),
  ]
    .filter(Boolean)
    .join(", ");

  return (
    <article className="flex flex-col rounded-xl border border-borde bg-panel p-5">
      <div className="flex items-center gap-5">
        <div className="w-24 shrink-0">
          <SpoolGraphic
            color={spool.color_hex}
            level={Number(spool.remaining_grams) / Number(spool.initial_grams)}
          />
        </div>
        <div className="min-w-0">
          <h3 className="font-semibold break-words">
            {spool.material} {spool.color_name}
          </h3>
          <p className="text-sm break-words text-texto-suave">{spool.brand}</p>
          <p className="mt-2 text-2xl font-bold tabular-nums">
            {formatGrams(spool.remaining_grams)}
          </p>
          <p className="text-sm text-texto-suave">
            de {formatGrams(spool.initial_grams)}
          </p>
        </div>
      </div>

      <p className="mt-4 text-sm break-words text-texto-suave">
        {purchase || "Sin datos de compra"}
      </p>
      {error && (
        <p role="alert" className="mt-2 text-sm text-error">
          {error}
        </p>
      )}

      {/* mt-auto empuja las acciones al final, para alinear las tarjetas. */}
      <div className="mt-auto flex flex-wrap gap-x-5 pt-3">
        {!spool.is_archived && (
          <>
            <button
              onClick={() => setOpen("correct")}
              className={buttonStyles.text}
            >
              Corregir gramos
            </button>
            <button
              onClick={() => setOpen("edit")}
              className={buttonStyles.text}
            >
              Editar
            </button>
          </>
        )}
        <button
          onClick={() => setOpen("history")}
          className={buttonStyles.text}
        >
          Historial
        </button>
        <button onClick={toggleArchived} className={buttonStyles.text}>
          {spool.is_archived ? "Recuperar" : "Archivar"}
        </button>
        <button
          onClick={() => setOpen("delete")}
          className={buttonStyles.textDanger}
        >
          Eliminar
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
    </article>
  );
}
