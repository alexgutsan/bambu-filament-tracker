import { api, type Usage } from "../api";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";
import { t } from "../language";

type AdjustFormProps = {
  usage: Usage;
  onClose: () => void;
  onSaved: () => Promise<void>;
};

/** Corrige los gramos de un filamento que ya está descontado. */
export function AdjustForm({ usage, onClose, onSaved }: AdjustFormProps) {
  return (
    <FormDialog
      title={`${t("Ajustar", "Adjust")} ${usage.filament}`}
      submitLabel={t("Guardar ajuste", "Save adjustment")}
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
        {t(
          "Escribe los gramos que gastó de verdad. La diferencia se aplicará a la bobina.",
          "Enter the grams it really used. The difference will be applied to the spool.",
        )}
      </p>
      <Field
        label={t("Gramos gastados", "Grams used")}
        name="grams"
        type="number"
        min="0"
        max="100000"
        step="0.01"
        defaultValue={usage.grams}
        required
      />
      <Field
        label={t("Motivo", "Reason")}
        name="reason"
        required
        maxLength={100}
      />
    </FormDialog>
  );
}
