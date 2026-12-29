import { useState } from "react";
import { api, type Printer } from "../api";
import { buttonStyles } from "../styles";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

type PrinterPanelProps = {
  /** undefined si todavía no se ha configurado ninguna. */
  printer: Printer | undefined;
  onChange: () => Promise<void>;
};

/** Datos de la impresora y su formulario. */
export function PrinterPanel({ printer, onChange }: PrinterPanelProps) {
  const [editing, setEditing] = useState(false);

  return (
    <section className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-borde bg-panel px-5 py-4">
      <div>
        <h2 className="font-semibold">
          {printer ? printer.name : "Tu impresora"}
        </h2>
        <p className="text-sm text-texto-suave">
          {printer
            ? `Bambu Lab ${printer.model}, sin conexión directa por ahora`
            : "Configúrala para poder importar después sus trabajos."}
        </p>
      </div>
      <button
        onClick={() => setEditing(true)}
        className={buttonStyles.secondary}
      >
        {printer ? "Editar impresora" : "Configurar impresora"}
      </button>

      {editing && (
        <FormDialog
          title={printer ? "Editar impresora" : "Configurar impresora"}
          submitLabel="Guardar impresora"
          onClose={() => setEditing(false)}
          onSubmit={async (field) => {
            const data = { name: field("name"), model: field("model") };
            if (printer) await api.updatePrinter(printer.id, data);
            else await api.createPrinter(data);
            await onChange();
          }}
        >
          <Field
            label="Nombre"
            name="name"
            defaultValue={printer?.name ?? "Mi P2S"}
            required
            maxLength={100}
          />
          <Field
            label="Modelo"
            name="model"
            defaultValue={printer?.model ?? "P2S"}
            required
            maxLength={100}
          />
        </FormDialog>
      )}
    </section>
  );
}
