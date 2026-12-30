import { useState } from "react";
import { api, type Printer, type Spool } from "../api";
import { buttonStyles } from "../styles";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";
import { SpoolSelect } from "./spool-select";
import { t } from "../language";

type ManualJobFormProps = {
  printer: Printer;
  spools: Spool[];
  onClose: () => void;
  onSaved: () => Promise<void>;
};

/** La hora actual con el formato que pide el campo de fecha: 2026-12-29T18:30. */
function currentTime(): string {
  const now = new Date();
  // toISOString da la hora de Londres: se compensa la diferencia con la local.
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
  return now.toISOString().slice(0, 16);
}

/** Añade un trabajo que no está en Bambu Lab y lo descuenta al guardarlo. */
export function ManualJobForm({
  printer,
  spools,
  onClose,
  onSaved,
}: ManualJobFormProps) {
  // Cuántas bobinas gastó. Cada una es una línea con su bobina y sus gramos.
  const [lines, setLines] = useState(1);
  const available = spools.filter((spool) => !spool.is_archived);

  return (
    <FormDialog
      title={t("Añadir trabajo", "Add job")}
      submitLabel={t("Añadir y descontar", "Add and deduct")}
      onClose={onClose}
      onSubmit={async (field) => {
        await api.addJob(printer.id, {
          name: field("name"),
          // El navegador entiende la fecha en hora local y la envía con su zona.
          finished_at: new Date(field("finished_at")).toISOString(),
          usages: Array.from({ length: lines }, (_, i) => ({
            spool_id: Number(field(`spool_${i}`)),
            grams: field(`grams_${i}`),
          })),
        });
        await onSaved();
      }}
    >
      <p className="text-texto-suave">
        {available.length > 0
          ? t(
              "Para impresiones que no aparecen en Bambu Lab. Los gramos se descuentan al guardar.",
              "For prints that do not appear in Bambu Lab. The grams are deducted when you save.",
            )
          : t(
              "No tienes bobinas en uso. Añade una antes de apuntar un trabajo.",
              "You have no spools in use. Add one before adding a job.",
            )}
      </p>
      <Field label={t("Nombre", "Name")} name="name" required maxLength={100} />
      <Field
        label={t("Cuándo terminó", "When it finished")}
        name="finished_at"
        type="datetime-local"
        defaultValue={currentTime()}
        required
      />
      {Array.from({ length: lines }, (_, i) => (
        <div key={i} className="grid grid-cols-[1fr_7rem] gap-3">
          <label className="grid min-w-0 content-start gap-1 text-sm">
            <span className="font-medium">{t("Bobina", "Spool")}</span>
            <SpoolSelect name={`spool_${i}`} spools={available} required />
          </label>
          <Field
            label={t("Gramos", "Grams")}
            name={`grams_${i}`}
            type="number"
            min="0.01"
            max="100000"
            step="0.01"
            required
          />
        </div>
      ))}
      <div className="flex gap-5">
        <button
          type="button"
          onClick={() => setLines(lines + 1)}
          className={buttonStyles.text}
        >
          {t("Añadir otra bobina", "Add another spool")}
        </button>
        {lines > 1 && (
          <button
            type="button"
            onClick={() => setLines(lines - 1)}
            className={buttonStyles.text}
          >
            {t("Quitar la última", "Remove the last one")}
          </button>
        )}
      </div>
    </FormDialog>
  );
}
