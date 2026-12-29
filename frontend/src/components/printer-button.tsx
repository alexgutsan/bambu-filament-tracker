import { useState } from "react";
import { api, type Printer } from "../api";
import { buttonStyles } from "../styles";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

type PrinterButtonProps = {
  /** undefined si todavía no se ha configurado ninguna. */
  printer: Printer | undefined;
  onChange: () => Promise<void>;
};

/** Botón de la cabecera con la impresora. Al pulsarlo se configura. */
export function PrinterButton({ printer, onChange }: PrinterButtonProps) {
  const [editing, setEditing] = useState(false);
  const title = printer ? "Editar impresora" : "Configurar impresora";

  return (
    <>
      <button
        onClick={() => setEditing(true)}
        aria-label={printer ? `${title}: ${printer.name}` : undefined}
        className={`${buttonStyles.secondary} ${printer ? "py-1.5!" : ""}`}
      >
        {printer ? (
          <span className="flex items-center gap-2.5 text-left leading-tight">
            <span className="size-2 shrink-0 rounded-full bg-carrete-borde" />
            <span className="min-w-0">
              <span className="block max-w-36 truncate">{printer.name}</span>
              <span className="block text-xs font-normal text-texto-suave">
                {printer.model}, sin conexión
              </span>
            </span>
          </span>
        ) : (
          title
        )}
      </button>

      {editing && (
        <FormDialog
          title={title}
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
    </>
  );
}
