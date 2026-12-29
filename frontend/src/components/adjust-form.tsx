import { api, type Usage } from "../api";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

type AdjustFormProps = {
  usage: Usage;
  onClose: () => void;
  onSaved: () => Promise<void>;
};

/** Corrige los gramos de un filamento que ya está descontado. */
export function AdjustForm({ usage, onClose, onSaved }: AdjustFormProps) {
  return (
    <FormDialog
      title={`Ajustar ${usage.filament}`}
      submitLabel="Guardar ajuste"
      onClose={onClose}
      onSubmit={async (field) => {
        await api.adjustUsage(usage.id, {
          grams: field("grams"),
          reason: field("reason"),
        });
        await onSaved();
      }}
    >
      <p className="text-texto-suave">
        Escribe los gramos que gastó de verdad. La diferencia se aplicará a la
        bobina.
      </p>
      <Field
        label="Gramos gastados"
        name="grams"
        type="number"
        min="0"
        max="100000"
        step="0.01"
        defaultValue={usage.grams}
        required
      />
      <Field label="Motivo" name="reason" required maxLength={100} />
    </FormDialog>
  );
}
