import { api, type Spool } from "../api";
import { formatGrams } from "../format";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";
import { t } from "../language";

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
  const name = `${spool.material} ${spool.color_name}`;
  const left = formatGrams(spool.remaining_grams);

  return (
    <FormDialog
      title={t("Corregir gramos", "Correct grams")}
      submitLabel={t("Guardar corrección", "Save correction")}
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
        {t(
          `Según la aplicación, a ${name} le quedan ${left}.`,
          `According to the app, ${name} has ${left} left.`,
        )}
      </p>
      <Field
        label={t("Gramos que quedan de verdad", "Grams really left")}
        name="actual_grams"
        type="number"
        min="0"
        max="100000"
        step="0.01"
        defaultValue={spool.remaining_grams}
        hint={t(
          "Si la pesas, resta el peso del carrete vacío.",
          "If you weigh it, subtract the weight of the empty spool.",
        )}
        required
      />
      <Field
        label={t("Motivo", "Reason")}
        name="reason"
        defaultValue={t("Bobina pesada", "Spool weighed")}
        required
        maxLength={100}
      />
    </FormDialog>
  );
}
