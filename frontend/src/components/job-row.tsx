import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";
import { api, type Job, type Spool, type Usage } from "../api";
import {
  formatDayAndTime,
  formatDuration,
  formatGrams,
  formatPrice,
} from "../format";
import { buttonStyles, cardStyle } from "../styles";
import { AdjustForm } from "./adjust-form";
import { ApplyForm } from "./apply-form";
import { ColorDot } from "./color-dot";
import { DeleteJobForm } from "./delete-job-form";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";
import { Icon, type IconName } from "./icon";

const resultView: Record<
  Job["result"],
  { text: string; icon: IconName; style: string }
> = {
  success: { text: "Terminado", icon: "check", style: "bg-salvia" },
  failed: { text: "Fallido", icon: "cross", style: "bg-arcilla" },
  cancelled: { text: "Cancelado", icon: "stop", style: "bg-arena" },
};

const statusView: Record<Job["stock_status"], { text: string; style: string }> =
  {
    pending: { text: "Sin descontar", style: "bg-arcilla" },
    applied: { text: "Descontado", style: "bg-salvia" },
    reverted: { text: "Revertido", style: "bg-fondo" },
    skipped: { text: "Ya contado", style: "bg-arena" },
  };

type JobRowProps = {
  job: Job;
  spools: Spool[];
  onChange: () => Promise<void>;
};

/** Un trabajo en una línea. Al pulsarla se despliega con su detalle y acciones. */
export function JobRow({ job, spools, onChange }: JobRowProps) {
  // Qué ventana está abierta. Para ajustar, se guarda el consumo elegido.
  const [open, setOpen] = useState<
    "apply" | "revert" | "skip" | "delete" | Usage | null
  >(null);
  const [expanded, setExpanded] = useState(false);
  const close = () => setOpen(null);
  const result = resultView[job.result];
  const status = statusView[job.stock_status];
  const applied = job.stock_status === "applied";

  // "PLA Negro de Bambu Lab (15 g), PLA Negro de Sunlu (24,65 g)"
  const takenFrom = job.taken
    .map(({ spool_name, grams }) => `${spool_name} (${formatGrams(grams)})`)
    .join(", ");

  return (
    <article className={`${cardStyle} min-w-0 overflow-hidden`}>
      <button
        onClick={() => setExpanded(!expanded)}
        aria-expanded={expanded}
        className="grid w-full cursor-pointer grid-cols-[2.75rem_1fr] items-center gap-x-4 gap-y-3 px-5 py-4 text-left transition-colors hover:bg-fondo/60 sm:grid-cols-[2.75rem_1fr_8rem_6rem_9rem] sm:gap-x-6 sm:px-6"
      >
        <span
          className={`grid size-11 place-items-center rounded-2xl ${result.style}`}
        >
          <Icon name={result.icon} />
        </span>
        <span className="min-w-0">
          <span className="block text-lg font-semibold break-words">
            {job.name}
          </span>
          <span className="block text-sm text-texto-suave">
            {result.text}, {formatDayAndTime(job.finished_at)}
            {job.duration_minutes !== null && (
              <span className="block">
                {job.result === "success" ? "Tardó" : "Duró"}{" "}
                {formatDuration(job.duration_minutes)}
              </span>
            )}
          </span>
        </span>
        {/* En el móvil van en una línea; en pantallas anchas, "contents" hace
            que cada dato ocupe su propia columna. */}
        <span className="col-start-2 flex flex-wrap items-center gap-3 sm:contents">
          <span className="flex flex-wrap gap-1 sm:justify-end">
            {job.usages.map((usage) => (
              <ColorDot key={usage.id} color={usage.color_hex} />
            ))}
          </span>
          <span className="font-semibold tabular-nums sm:text-right">
            {formatGrams(job.total_grams)}
            {job.cost !== null && (
              <span className="block text-sm font-normal text-texto-suave">
                ≈ {formatPrice(job.cost)}
              </span>
            )}
          </span>
          <span
            className={`rounded-full px-3 py-1 text-sm font-medium sm:justify-self-end ${status.style}`}
          >
            {status.text}
          </span>
        </span>
      </button>

      <AnimatePresence initial={false}>
        {expanded && (
          <motion.div
            className="overflow-hidden"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25, ease: "easeOut" }}
          >
            <div className="px-5 pb-5 sm:px-6">
              <ul className="divide-y divide-borde border-t border-borde">
                {job.usages.map((usage) => (
                  <li key={usage.id} className="flex items-center gap-3 py-2">
                    <ColorDot color={usage.color_hex} />
                    <span className="min-w-0 flex-1 break-words">
                      {usage.filament}
                    </span>
                    <span className="font-medium whitespace-nowrap tabular-nums">
                      {formatGrams(usage.grams)}
                    </span>
                    {applied && (
                      <button
                        onClick={() => setOpen(usage)}
                        aria-label={`Ajustar ${usage.filament}`}
                        className={buttonStyles.text}
                      >
                        Ajustar
                      </button>
                    )}
                  </li>
                ))}
              </ul>

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-borde pt-3">
                <div className="min-w-0">
                  {takenFrom && (
                    <p className="text-sm text-texto-suave">
                      Descontado de {takenFrom}
                    </p>
                  )}
                  {job.stock_status === "skipped" && (
                    <p className="text-sm text-texto-suave">
                      Tus bobinas ya lo tenían en cuenta: no se ha descontado.
                    </p>
                  )}
                  {job.cost !== null && !applied && (
                    <p className="text-sm text-texto-suave">
                      Coste estimado con el precio medio de tus bobinas.
                    </p>
                  )}
                </div>
                <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
                  <button
                    onClick={() => setOpen("delete")}
                    className={buttonStyles.textDanger}
                  >
                    Eliminar
                  </button>
                  {job.stock_status === "pending" && (
                    <button
                      onClick={() => setOpen("skip")}
                      className={buttonStyles.secondary}
                    >
                      Ya contado
                    </button>
                  )}
                  {applied ? (
                    <button
                      onClick={() => setOpen("revert")}
                      className={buttonStyles.secondary}
                    >
                      Revertir descuento
                    </button>
                  ) : (
                    <button
                      onClick={() => setOpen("apply")}
                      className={buttonStyles.primary}
                    >
                      {job.stock_status === "reverted"
                        ? "Volver a descontar"
                        : "Descontar"}
                    </button>
                  )}
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {open === "delete" && (
        <DeleteJobForm job={job} onClose={close} onSaved={onChange} />
      )}
      {open === "apply" && (
        <ApplyForm
          job={job}
          spools={spools}
          onClose={close}
          onSaved={onChange}
        />
      )}
      {open === "revert" && (
        <FormDialog
          title="Revertir descuento"
          submitLabel="Revertir descuento"
          onClose={close}
          onSubmit={async (field) => {
            await api.revertJob(job.id, field("reason"));
            await onChange();
          }}
        >
          <p className="text-texto-suave">
            Los gramos volverán a {takenFrom || "sus bobinas"}. Podrás descontar
            el trabajo de nuevo.
          </p>
          <Field label="Motivo" name="reason" required maxLength={100} />
        </FormDialog>
      )}
      {open === "skip" && (
        <FormDialog
          title="Marcar como ya contado"
          submitLabel="Marcar como ya contado"
          onClose={close}
          onSubmit={async () => {
            await api.skipJob(job.id);
            await onChange();
          }}
        >
          <p>
            Los gramos de tus bobinas no cambiarán. Úsalo si ya apuntaste lo que
            les queda después de esta impresión.
          </p>
        </FormDialog>
      )}
      {typeof open === "object" && open !== null && (
        <AdjustForm usage={open} onClose={close} onSaved={onChange} />
      )}
    </article>
  );
}
