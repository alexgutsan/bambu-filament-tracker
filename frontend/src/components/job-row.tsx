import { useState } from "react";
import { api, type Job, type Spool, type Usage } from "../api";
import { formatDayAndTime, formatDuration, formatGrams } from "../format";
import { buttonStyles } from "../styles";
import { AdjustForm } from "./adjust-form";
import { ApplyForm } from "./apply-form";
import { ColorDot } from "./color-dot";
import { DeleteJobForm } from "./delete-job-form";
import { ExpandableRow } from "./expandable-row";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";
import type { IconName } from "./icon";
import { TimesForm } from "./times-form";
import { t } from "../language";

const resultView: Record<
  Job["result"],
  { text: string; icon: IconName; style: string }
> = {
  success: {
    text: t("Terminado", "Finished"),
    icon: "check",
    style: "bg-salvia",
  },
  failed: { text: t("Fallido", "Failed"), icon: "cross", style: "bg-arcilla" },
  cancelled: {
    text: t("Cancelado", "Cancelled"),
    icon: "stop",
    style: "bg-arena",
  },
};

const statusView: Record<Job["stock_status"], { text: string; style: string }> =
  {
    pending: { text: t("Sin descontar", "Not deducted"), style: "bg-arcilla" },
    applied: { text: t("Descontado", "Deducted"), style: "bg-salvia" },
    reverted: { text: t("Revertido", "Undone"), style: "bg-fondo" },
    skipped: { text: t("Ya contado", "Already counted"), style: "bg-arena" },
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
    "apply" | "revert" | "skip" | "delete" | "times" | Usage | null
  >(null);
  const close = () => setOpen(null);
  const result = resultView[job.result];
  const status = statusView[job.stock_status];
  const applied = job.stock_status === "applied";

  // "PLA Negro de Bambu Lab (15 g), PLA Negro de Sunlu (24,65 g)"
  const takenFrom = job.taken
    .map(({ spool_name, grams }) => `${spool_name} (${formatGrams(grams)})`)
    .join(", ");

  return (
    <ExpandableRow
      icon={result.icon}
      iconStyle={result.style}
      title={
        job.times > 1
          ? `${job.name} (${job.times} ${t("veces", "times")})`
          : job.name
      }
      info={
        <>
          {result.text}, {formatDayAndTime(job.finished_at)}
          {job.duration_minutes !== null && (
            <span className="block">
              {job.result === "success"
                ? t("Tardó", "Took")
                : t("Duró", "Ran for")}{" "}
              {formatDuration(job.duration_minutes)}
              {job.times > 1 && t(" en total", " in total")}
            </span>
          )}
        </>
      }
      colors={job.usages.map((usage) => usage.color_hex)}
      grams={job.total_grams}
      cost={job.cost}
      status={status}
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
                  aria-label={`${t("Ajustar", "Adjust")} ${usage.filament}`}
                  className={buttonStyles.text}
                >
                  {t("Ajustar", "Adjust")}
                </button>
              )}
            </li>
          ))}
        </ul>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-borde pt-3">
          <div className="min-w-0">
            {takenFrom && (
              <p className="text-sm text-texto-suave">
                {t("Descontado de", "Deducted from")} {takenFrom}
              </p>
            )}
            {job.stock_status === "skipped" && (
              <p className="text-sm text-texto-suave">
                {t(
                  "Tus bobinas ya lo tenían en cuenta: no se ha descontado.",
                  "Your spools already took it into account: nothing was deducted.",
                )}
              </p>
            )}
            {job.cost !== null && !applied && (
              <p className="text-sm text-texto-suave">
                {t(
                  "Coste estimado con el precio medio de tus bobinas.",
                  "Cost estimated from the average price of your spools.",
                )}
              </p>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
            <button
              onClick={() => setOpen("delete")}
              className={buttonStyles.textDanger}
            >
              {t("Eliminar", "Delete")}
            </button>
            <button
              onClick={() => setOpen("times")}
              className={buttonStyles.text}
            >
              {t("Repeticiones", "Repeats")}
            </button>
            {job.stock_status === "pending" && (
              <button
                onClick={() => setOpen("skip")}
                className={buttonStyles.secondary}
              >
                {t("Ya contado", "Already counted")}
              </button>
            )}
            {applied ? (
              <button
                onClick={() => setOpen("revert")}
                className={buttonStyles.secondary}
              >
                {t("Revertir descuento", "Undo deduction")}
              </button>
            ) : (
              <button
                onClick={() => setOpen("apply")}
                className={buttonStyles.primary}
              >
                {job.stock_status === "reverted"
                  ? t("Volver a descontar", "Deduct again")
                  : t("Descontar", "Deduct")}
              </button>
            )}
          </div>
        </div>
      </div>

      {open === "delete" && (
        <DeleteJobForm job={job} onClose={close} onSaved={onChange} />
      )}
      {open === "times" && (
        <TimesForm job={job} onClose={close} onSaved={onChange} />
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
          title={t("Revertir descuento", "Undo deduction")}
          submitLabel={t("Revertir descuento", "Undo deduction")}
          onClose={close}
          onSubmit={async (field) => {
            await api.revertJob(job.id, field("reason"));
            await onChange();
          }}
        >
          <p className="text-texto-suave">
            {t(
              `Los gramos volverán a ${takenFrom || "sus bobinas"}. Podrás descontar el trabajo de nuevo.`,
              `The grams will go back to ${takenFrom || "their spools"}. You will be able to deduct the job again.`,
            )}
          </p>
          <Field
            label={t("Motivo", "Reason")}
            name="reason"
            required
            maxLength={100}
          />
        </FormDialog>
      )}
      {open === "skip" && (
        <FormDialog
          title={t("Marcar como ya contado", "Mark as already counted")}
          submitLabel={t("Marcar como ya contado", "Mark as already counted")}
          onClose={close}
          onSubmit={async () => {
            await api.skipJob(job.id);
            await onChange();
          }}
        >
          <p>
            {t(
              "Los gramos de tus bobinas no cambiarán. Úsalo si ya apuntaste lo que les queda después de esta impresión.",
              "The grams of your spools will not change. Use this if you already entered what is left after this print.",
            )}
          </p>
        </FormDialog>
      )}
      {typeof open === "object" && open !== null && (
        <AdjustForm usage={open} onClose={close} onSaved={onChange} />
      )}
    </ExpandableRow>
  );
}
