import { useState } from "react";
import { api, type Job, type Spool, type Usage } from "../api";
import { formatDayAndTime, formatGrams } from "../format";
import { buttonStyles } from "../styles";
import { AdjustForm } from "./adjust-form";
import { ApplyForm } from "./apply-form";
import { DeleteJobForm } from "./delete-job-form";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

const resultLabels: Record<Job["result"], string> = {
  success: "Terminado",
  failed: "Fallido",
  cancelled: "Cancelado",
};

const statusView: Record<Job["stock_status"], { text: string; style: string }> =
  {
    pending: { text: "Sin descontar", style: "border-texto" },
    applied: { text: "Descontado", style: "border-acento text-acento" },
    reverted: { text: "Revertido", style: "border-borde text-texto-suave" },
  };

type JobCardProps = {
  job: Job;
  spools: Spool[];
  onChange: () => Promise<void>;
};

/** Un trabajo con su consumo y las acciones que permite su estado. */
export function JobCard({ job, spools, onChange }: JobCardProps) {
  // Qué ventana está abierta. Para ajustar, se guarda el consumo elegido.
  const [open, setOpen] = useState<
    "apply" | "revert" | "delete" | Usage | null
  >(null);
  const close = () => setOpen(null);
  const status = statusView[job.stock_status];
  const applied = job.stock_status === "applied";

  // "PLA Negro de Bambu Lab (15 g), PLA Negro de Sunlu (24,65 g)"
  const takenFrom = job.taken
    .map(({ spool_name, grams }) => `${spool_name} (${formatGrams(grams)})`)
    .join(", ");

  return (
    <article className="min-w-0 rounded-xl border border-borde bg-panel p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="font-semibold break-words">{job.name}</h3>
          <p className="text-sm text-texto-suave">
            {resultLabels[job.result]}, {formatDayAndTime(job.finished_at)}
          </p>
        </div>
        <span
          className={`rounded-full border px-1.5 py-1 sm:px-3 text-sm font-medium ${status.style}`}
        >
          {status.text}
        </span>
      </div>

      {/* Si la tabla no cabe, se desplaza dentro de su tarjeta. "relative" evita
          que su texto oculto ensanche la página. */}
      <div className="relative mt-4 overflow-x-auto">
        <table className="w-full text-right text-sm tabular-nums">
          <thead className="text-texto-suave">
            <tr>
              <th className="py-1 pr-3 text-left font-medium">Filamento</th>
              <th className="px-1.5 py-1 sm:px-3 font-medium">Impresión</th>
              <th className="px-1.5 py-1 sm:px-3 font-medium">Purga</th>
              <th className="px-1.5 py-1 sm:px-3 font-medium">Desecho</th>
              {applied && (
                <th className="py-1 pl-3">
                  <span className="sr-only">Acciones</span>
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            {job.usages.map((usage) => (
              <tr key={usage.id} className="border-t border-borde">
                <td className="py-1 pr-3 text-left">{usage.filament}</td>
                <td className="px-1.5 py-1 sm:px-3 whitespace-nowrap">
                  {formatGrams(usage.print_grams)}
                </td>
                <td className="px-1.5 py-1 sm:px-3 whitespace-nowrap">
                  {formatGrams(usage.purge_grams)}
                </td>
                <td className="px-1.5 py-1 sm:px-3 whitespace-nowrap">
                  {formatGrams(usage.waste_grams)}
                </td>
                {applied && (
                  <td className="py-1 pr-2 pl-1.5 sm:pl-3">
                    <button
                      onClick={() => setOpen(usage)}
                      aria-label={`Ajustar ${usage.filament}`}
                      className={buttonStyles.text}
                    >
                      Ajustar
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-borde pt-3">
        <div className="min-w-0">
          <p className="font-semibold tabular-nums">
            Total: {formatGrams(job.total_grams)}
          </p>
          {takenFrom && (
            <p className="text-sm text-texto-suave">
              Descontado de {takenFrom}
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
              {job.stock_status === "pending"
                ? "Descontar"
                : "Volver a descontar"}
            </button>
          )}
        </div>
      </div>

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
      {typeof open === "object" && open !== null && (
        <AdjustForm usage={open} onClose={close} onSaved={onChange} />
      )}
    </article>
  );
}
