import { api, type Job } from "../api";
import { FormDialog } from "./form-dialog";

type DeleteJobFormProps = {
  job: Job;
  onClose: () => void;
  onSaved: () => Promise<void>;
};

/** Pide confirmación antes de eliminar un trabajo. */
export function DeleteJobForm({ job, onClose, onSaved }: DeleteJobFormProps) {
  return (
    <FormDialog
      title={`Eliminar ${job.name}`}
      submitLabel="Eliminar trabajo"
      danger
      onClose={onClose}
      onSubmit={async (field) => {
        // Una casilla marcada vale "on"; sin marcar, el campo no existe.
        await api.deleteJob(job.id, field("return_grams") === "on");
        await onSaved();
      }}
    >
      <p>
        El trabajo desaparecerá de la lista y no volverá al traer los de Bambu
        Lab. Si vino de un archivo, puedes importarlo de nuevo.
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
            Devolver los gramos a las bobinas
            <span className="block text-sm text-texto-suave">
              Desmárcalo si la impresión se hizo y solo quieres limpiar la
              lista.
            </span>
          </span>
        </label>
      )}
    </FormDialog>
  );
}
