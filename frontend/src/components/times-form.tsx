import { api, type Job } from "../api";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";
import { t } from "../language";

type TimesFormProps = {
  job: Job;
  onClose: () => void;
  onSaved: () => Promise<void>;
};

const onDeduct = t(
  "Al descontarlo se restarán los gramos de todas las veces.",
  "When you deduct it, the grams of every print will be subtracted.",
);

/** Qué pasa con las bobinas al cambiar las veces, según el estado del trabajo. */
const effect: Record<Job["stock_status"], string> = {
  pending: onDeduct,
  reverted: onDeduct,
  skipped: t(
    "Está marcado como ya contado: cambiarán las estadísticas, pero no los gramos de tus bobinas.",
    "It is marked as already counted: the statistics will change, but not the grams of your spools.",
  ),
  applied: t(
    "La diferencia de gramos se aplicará a la misma bobina. Si usaste otra, revierte primero el descuento, cambia las veces y vuelve a descontarlo.",
    "The difference in grams will be applied to the same spool. If you used another one, undo the deduction first, change the number of times and deduct it again.",
  ),
};

/** Indica cuántas veces se imprimió un trabajo. */
export function TimesForm({ job, onClose, onSaved }: TimesFormProps) {
  return (
    <FormDialog
      title={`${t("Repeticiones de", "Repeats of")} ${job.name}`}
      submitLabel={t("Guardar", "Save")}
      onClose={onClose}
      onSubmit={async (field) => {
        await api.setJobTimes(job.id, Number(field("times")));
        await onSaved();
      }}
    >
      <p className="text-texto-suave">
        {t(
          "Úsalo si lo repetiste y Bambu Lab no lo trae como otro trabajo. Los gramos, el coste y el tiempo se multiplicarán.",
          "Use this if you repeated it and Bambu Lab does not import it as another job. The grams, cost and time will be multiplied.",
        )}
      </p>
      <Field
        label={t("Veces que se imprimió en total", "Times printed in total")}
        name="times"
        type="number"
        min="1"
        max="100"
        step="1"
        defaultValue={job.times}
        hint={t(
          "Cuenta también la primera: si lo repetiste una vez, son 2.",
          "Count the first one too: if you repeated it once, that is 2.",
        )}
        required
      />
      <p className="text-sm text-texto-suave">{effect[job.stock_status]}</p>
    </FormDialog>
  );
}
