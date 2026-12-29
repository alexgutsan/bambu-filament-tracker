import { useState } from "react";
import { api, type Printer, type Spool } from "../api";
import { formatGrams } from "../format";
import { buttonStyles } from "../styles";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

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
      title="Añadir trabajo"
      submitLabel="Añadir y descontar"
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
          ? "Para impresiones que no aparecen en Bambu Lab. Los gramos se descuentan al guardar."
          : "No tienes bobinas en uso. Añade una antes de apuntar un trabajo."}
      </p>
      <Field label="Nombre" name="name" required maxLength={100} />
      <Field
        label="Cuándo terminó"
        name="finished_at"
        type="datetime-local"
        defaultValue={currentTime()}
        required
      />
      {Array.from({ length: lines }, (_, i) => (
        <div key={i} className="grid grid-cols-[1fr_7rem] gap-3">
          <label className="grid min-w-0 content-start gap-1 text-sm">
            <span className="font-medium">Bobina</span>
            <select
              name={`spool_${i}`}
              required
              className="h-11 w-full rounded-xl border border-borde bg-fondo px-3 text-base"
            >
              <option value="">Elige una bobina</option>
              {available.map((spool) => (
                <option key={spool.id} value={spool.id}>
                  {spool.material} {spool.color_name}, {spool.brand} (quedan{" "}
                  {formatGrams(spool.remaining_grams)})
                </option>
              ))}
            </select>
          </label>
          <Field
            label="Gramos"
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
          Añadir otra bobina
        </button>
        {lines > 1 && (
          <button
            type="button"
            onClick={() => setLines(lines - 1)}
            className={buttonStyles.text}
          >
            Quitar la última
          </button>
        )}
      </div>
    </FormDialog>
  );
}
