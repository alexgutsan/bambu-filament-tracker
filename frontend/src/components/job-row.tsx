import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";
import { api, type Job, type Spool, type Usage } from "../api";
import { formatDayAndTime, formatGrams } from "../format";
import { buttonStyles, cardStyle } from "../styles";
import type { Breakdown } from "../usage-kinds";
import { AdjustForm } from "./adjust-form";
import { ApplyForm } from "./apply-form";
import { DeleteJobForm } from "./delete-job-form";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";
import { Icon, type IconName } from "./icon";
import { UsageBar } from "./usage-bar";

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
    "apply" | "revert" | "delete" | Usage | null
  >(null);
  const [expanded, setExpanded] = useState(false);
  const close = () => setOpen(null);
  const result = resultView[job.result];
  const status = statusView[job.stock_status];
  const applied = job.stock_status === "applied";

  // Suma de los filamentos, para dibujar el reparto del trabajo.
  const sum = (key: keyof Breakdown) =>
    String(job.usages.reduce((total, usage) => total + Number(usage[key]), 0));
  const breakdown = {
    print_grams: sum("print_grams"),
    purge_grams: sum("purge_grams"),
    waste_grams: sum("waste_grams"),
  };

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
          </span>
        </span>
        <span className="max-sm:col-start-2">
          <UsageBar usage={breakdown} />
        </span>
        <span className="font-semibold tabular-nums max-sm:col-start-2 sm:text-right">
          {formatGrams(job.total_grams)}
        </span>
        <span
          className={`justify-self-start rounded-full max-sm:col-start-2 px-3 py-1 text-sm font-medium sm:justify-self-end ${status.style}`}
        >
          {status.text}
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
              {/* Si la tabla no cabe, se desplaza dentro de su tarjeta. "relative" evita
          que su texto oculto ensanche la página. */}
              <div className="relative overflow-x-auto">
                <table className="w-full text-right text-sm tabular-nums">
                  <thead className="text-texto-suave">
                    <tr>
                      <th className="py-1 pr-3 text-left font-medium">
                        Filamento
                      </th>
                      <th className="px-1.5 py-1 sm:px-3 font-medium">
                        Impresión
                      </th>
                      <th className="px-1.5 py-1 sm:px-3 font-medium">Purga</th>
                      <th className="px-1.5 py-1 sm:px-3 font-medium">
                        Desecho
                      </th>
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
                        <td className="py-1 pr-3 text-left">
                          {usage.filament}
                        </td>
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
      {typeof open === "object" && open !== null && (
        <AdjustForm usage={open} onClose={close} onSaved={onChange} />
      )}
    </article>
  );
}
