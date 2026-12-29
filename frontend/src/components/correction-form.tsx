import { api, type Spool } from "../api";
import { formatGrams } from "../format";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

type CorrectionFormProps = {
  spool: Spool;
  onClose: () => void;
  onSaved: () => Promise<void>;
};

/** Corrige lo que queda en una bobina. El cambio se anota en su historial. */
export function CorrectionForm({
  spool,
  onClose,
  onSaved,
}: CorrectionFormProps) {
  return (
    <FormDialog
      title="Corregir gramos"
      submitLabel="Guardar corrección"
      onClose={onClose}
      onSubmit={async (field) => {
        await api.correctGrams(spool.id, {
          actual_grams: field("actual_grams"),
          reason: field("reason"),
        });
        await onSaved();
      }}
    >
      <p className="text-texto-suave">
        Según la aplicación, a {spool.material} {spool.color_name} le quedan{" "}
        {formatGrams(spool.remaining_grams)}.
      </p>
      <Field
        label="Gramos que quedan de verdad"
        name="actual_grams"
        type="number"
        min="0"
        max="100000"
        step="0.01"
        defaultValue={spool.remaining_grams}
        hint="Si la pesas, resta el peso del carrete vacío."
        required
      />
      <Field
        label="Motivo"
        name="reason"
        defaultValue="Bobina pesada"
        required
        maxLength={100}
      />
    </FormDialog>
  );
}
