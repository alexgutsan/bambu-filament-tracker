import { useEffect, useState } from "react";
import { api, type Movement, type Spool } from "../api";
import { formatDayAndTime, formatGrams } from "../format";
import { buttonStyles } from "../styles";
import { Dialog } from "./dialog";
import { t } from "../language";

const typeLabels: Record<Movement["type"], string> = {
  initial: t("Alta", "Added"),
  consumption: t("Consumo", "Usage"),
  adjustment: t("Corrección", "Correction"),
  reversal: t("Reversión", "Undone"),
};

type HistoryDialogProps = { spool: Spool; onClose: () => void };

/** Todos los movimientos de una bobina, del más reciente al más antiguo. */
export function HistoryDialog({ spool, onClose }: HistoryDialogProps) {
  const [movements, setMovements] = useState<Movement[]>();
  const [error, setError] = useState("");

  // Pide los movimientos al abrirse la ventana.
  useEffect(() => {
    api
      .listMovements(spool.id)
      .then(setMovements)
      .catch((problem: Error) => setError(problem.message));
  }, [spool.id]);

  return (
    <Dialog
      title={`${t("Historial de", "History of")} ${spool.material} ${spool.color_name}`}
      onClose={onClose}
    >
      {error && (
        <p role="alert" className="mt-4 text-error">
          {error}
        </p>
      )}
      {!movements && !error && (
        <p className="mt-4 text-texto-suave">
          {t("Cargando movimientos…", "Loading history…")}
        </p>
      )}
      <ul className="mt-4 divide-y divide-borde">
        {movements?.map((movement) => (
          <li key={movement.id} className="flex justify-between gap-4 py-3">
            <div className="min-w-0">
              <p className="font-medium">{typeLabels[movement.type]}</p>
              <p className="text-sm break-words text-texto-suave">
                {movement.note}
              </p>
              <p className="text-sm text-texto-suave">
                {formatDayAndTime(movement.created_at)}
              </p>
            </div>
            <p className="font-medium whitespace-nowrap tabular-nums">
              {Number(movement.delta_grams) > 0 && "+"}
              {formatGrams(movement.delta_grams)}
            </p>
          </li>
        ))}
      </ul>
      <div className="mt-4 flex justify-end">
        <button onClick={onClose} className={buttonStyles.secondary}>
          {t("Cerrar", "Close")}
        </button>
      </div>
    </Dialog>
  );
}
