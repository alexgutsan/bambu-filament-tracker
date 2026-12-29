import { api, type Usage } from "../api";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

type AdjustFormProps = {
  usage: Usage;
  onClose: () => void;
  onSaved: () => Promise<void>;
};

/** Corrige el consumo de un filamento que ya está descontado. */
export function AdjustForm({ usage, onClose, onSaved }: AdjustFormProps) {
  // Los tres campos de gramos son iguales salvo el nombre y el valor.
  const grams = { type: "number", min: "0", max: "100000", step: "0.01" };

  return (
    <FormDialog
      title={`Ajustar ${usage.filament}`}
      submitLabel="Guardar ajuste"
      onClose={onClose}
      onSubmit={async (field) => {
        await api.adjustUsage(usage.id, {
          print_grams: field("print_grams"),
          purge_grams: field("purge_grams"),
          waste_grams: field("waste_grams"),
          reason: field("reason"),
        });
        await onSaved();
      }}
    >
      <p className="text-texto-suave">
        Escribe los gramos reales. La diferencia se aplicará a la bobina.
      </p>
      <div className="grid gap-4 sm:grid-cols-3">
        <Field
          {...grams}
          label="Impresión"
          name="print_grams"
          defaultValue={usage.print_grams}
          required
        />
        <Field
          {...grams}
          label="Purga"
          name="purge_grams"
          defaultValue={usage.purge_grams}
          required
        />
        <Field
          {...grams}
          label="Desecho"
          name="waste_grams"
          defaultValue={usage.waste_grams}
          required
        />
      </div>
      <Field label="Motivo" name="reason" required maxLength={100} />
    </FormDialog>
  );
}
