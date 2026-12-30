import { api, type Spool } from "../api";
import { formatGrams } from "../format";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";
import { t } from "../language";

type DeleteSpoolFormProps = {
  spool: Spool;
  onClose: () => void;
  onSaved: () => Promise<void>;
};

/** Pide confirmación antes de eliminar una bobina. */
export function DeleteSpoolForm({
  spool,
  onClose,
  onSaved,
}: DeleteSpoolFormProps) {
  const left = formatGrams(spool.remaining_grams);

  return (
    <FormDialog
      title={`${t("Eliminar", "Delete")} ${spool.material} ${spool.color_name}`}
      submitLabel={t("Eliminar bobina", "Delete spool")}
      danger
      onClose={onClose}
      onSubmit={async (field) => {
        await api.deleteSpool(spool.id, field("reason"));
        await onSaved();
      }}
    >
      <p>
        {t(
          `La bobina desaparecerá con los ${left} que le quedan. No se puede deshacer.`,
          `The spool will disappear with the ${left} it has left. This cannot be undone.`,
        )}
      </p>
      <p className="text-texto-suave">
        {t(
          "Los trabajos que la usaron no cambian. Si solo se ha terminado, puedes archivarla.",
          "The jobs that used it do not change. If it has just run out, you can archive it.",
        )}
      </p>
      <Field
        label={t("Motivo (opcional)", "Reason (optional)")}
        name="reason"
        maxLength={100}
      />
    </FormDialog>
  );
}
