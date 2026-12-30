import { api, type Job } from "../api";
import { FormDialog } from "./form-dialog";
import { t } from "../language";

type DeleteJobFormProps = {
  job: Job;
  onClose: () => void;
  onSaved: () => Promise<void>;
};

/** Pide confirmación antes de eliminar un trabajo. */
export function DeleteJobForm({ job, onClose, onSaved }: DeleteJobFormProps) {
  return (
    <FormDialog
      title={`${t("Eliminar", "Delete")} ${job.name}`}
      submitLabel={t("Eliminar trabajo", "Delete job")}
      danger
      onClose={onClose}
      onSubmit={async (field) => {
        // Una casilla marcada vale "on"; sin marcar, el campo no existe.
        await api.deleteJob(job.id, field("return_grams") === "on");
        await onSaved();
      }}
    >
      <p>
        {t(
          "El trabajo desaparecerá de la lista y no volverá al traer los de Bambu Lab.",
          "The job will disappear from the list and will not come back when you import from Bambu Lab.",
        )}
      </p>
      {job.stock_status === "applied" && (
        <label className="flex items-start gap-3">
          <input
            type="checkbox"
            name="return_grams"
            defaultChecked
            className="mt-1 size-4 accent-acento"
          />
          <span>
            {t(
              "Devolver los gramos a las bobinas",
              "Return the grams to the spools",
            )}
            <span className="block text-sm text-texto-suave">
              {t(
                "Desmárcalo si la impresión se hizo y solo quieres limpiar la lista.",
                "Uncheck it if the print was made and you only want to clean up the list.",
              )}
            </span>
          </span>
        </label>
      )}
    </FormDialog>
  );
}
