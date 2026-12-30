import { api, type Job } from "../api";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

type TimesFormProps = {
  job: Job;
  onClose: () => void;
  onSaved: () => Promise<void>;
};

/** Qué pasa con las bobinas al cambiar las veces, según el estado del trabajo. */
const effect: Record<Job["stock_status"], string> = {
  pending: "Al descontarlo se restarán los gramos de todas las veces.",
  reverted: "Al descontarlo se restarán los gramos de todas las veces.",
  skipped:
    "Está marcado como ya contado: cambiarán las estadísticas, pero no los gramos de tus bobinas.",
  applied:
    "La diferencia de gramos se aplicará a la misma bobina. Si usaste otra, revierte primero el descuento, cambia las veces y vuelve a descontarlo.",
};

/** Indica cuántas veces se imprimió un trabajo. */
export function TimesForm({ job, onClose, onSaved }: TimesFormProps) {
  return (
    <FormDialog
      title={`Repeticiones de ${job.name}`}
      submitLabel="Guardar"
      onClose={onClose}
      onSubmit={async (field) => {
        await api.setJobTimes(job.id, Number(field("times")));
        await onSaved();
      }}
    >
      <p className="text-texto-suave">
        Úsalo si lo repetiste y Bambu Lab no lo trae como otro trabajo. Los
        gramos, el coste y el tiempo se multiplicarán.
      </p>
      <Field
        label="Veces que se imprimió en total"
        name="times"
        type="number"
        min="1"
        max="100"
        step="1"
        defaultValue={job.times}
        hint="Cuenta también la primera: si lo repetiste una vez, son 2."
        required
      />
      <p className="text-sm text-texto-suave">{effect[job.stock_status]}</p>
    </FormDialog>
  );
}
