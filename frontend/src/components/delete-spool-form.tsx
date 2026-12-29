import { api, type Spool } from "../api";
import { formatGrams } from "../format";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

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
  return (
    <FormDialog
      title={`Eliminar ${spool.material} ${spool.color_name}`}
      submitLabel="Eliminar bobina"
      danger
      onClose={onClose}
      onSubmit={async (field) => {
        await api.deleteSpool(spool.id, field("reason"));
        await onSaved();
      }}
    >
      <p>
        La bobina desaparecerá con los {formatGrams(spool.remaining_grams)} que
        le quedan. No se puede deshacer.
      </p>
      <p className="text-texto-suave">
        Los trabajos que la usaron no cambian. Si solo se ha terminado, puedes
        archivarla.
      </p>
      <Field label="Motivo (opcional)" name="reason" maxLength={100} />
    </FormDialog>
  );
}
