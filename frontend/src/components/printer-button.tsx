import { useState } from "react";
import { api, type Printer } from "../api";
import { today } from "../format";
import { buttonStyles } from "../styles";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";
import { t } from "../language";

// Imagen de cada modelo, en frontend/public. Para añadir otro, guarda ahí su
// imagen y escribe aquí el modelo en mayúsculas. Sin imagen, solo sale el texto.
const images: Record<string, string> = {
  P2S: "/impresoras/p2s.svg",
};

type PrinterButtonProps = {
  /** undefined si todavía no se ha configurado ninguna. */
  printer: Printer | undefined;
  /** Si la cuenta de Bambu Lab está conectada. */
  connected: boolean;
  onChange: () => Promise<void>;
};

/** Botón de la cabecera con la impresora. Al pulsarlo se configura. */
export function PrinterButton({
  printer,
  connected,
  onChange,
}: PrinterButtonProps) {
  const [editing, setEditing] = useState(false);
  const title = printer
    ? t("Editar impresora", "Edit printer")
    : t("Configurar impresora", "Set up printer");
  const image = printer && images[printer.model.trim().toUpperCase()];

  /** Olvida el acceso guardado. Los trabajos ya traídos se conservan. */
  async function disconnect() {
    // Si falla, la ventana sigue mostrando la cuenta como conectada.
    await api.disconnectBambu().catch(() => {});
    await onChange();
  }

  return (
    <>
      <button
        onClick={() => setEditing(true)}
        aria-label={printer ? `${title}: ${printer.name}` : undefined}
        className={`${buttonStyles.secondary} group ${printer ? "py-1.5! max-sm:px-3!" : ""}`}
      >
        {printer ? (
          <span className="flex items-center gap-2.5 text-left leading-tight">
            {image && (
              // Margen negativo: sobresale un poco del botón sin agrandarlo.
              <img
                src={image}
                alt=""
                className="-my-3 -ml-2 size-14 max-sm:size-11 shrink-0 transition-transform duration-300 group-hover:scale-115 group-hover:-rotate-3"
              />
            )}
            <span className="min-w-0">
              <span className="block max-w-36 truncate max-sm:max-w-24">
                {printer.name}
              </span>
              <span className="flex items-center gap-1.5 text-xs font-normal text-texto-suave">
                <span
                  className={`size-1.5 shrink-0 rounded-full ${connected ? "bg-[#5f9a63]" : "bg-carrete-borde"}`}
                />
                {/* En el móvil no cabe el modelo: ya se ve en la imagen. */}
                <span className={image ? "max-sm:hidden" : ""}>
                  {printer.model},
                </span>
                {connected
                  ? t("conectada", "connected")
                  : t("sin conexión", "not connected")}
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
          submitLabel={t("Guardar impresora", "Save printer")}
          onClose={() => setEditing(false)}
          onSubmit={async (field) => {
            const data = {
              name: field("name"),
              model: field("model"),
              acquired_on: field("acquired_on"),
            };
            if (printer) await api.updatePrinter(printer.id, data);
            else await api.createPrinter(data);
            await onChange();
          }}
        >
          {image && <img src={image} alt="" className="mx-auto size-44" />}
          <Field
            label={t("Nombre", "Name")}
            name="name"
            defaultValue={printer?.name ?? t("Mi P2S", "My P2S")}
            required
            maxLength={100}
          />
          <Field
            label={t("Modelo", "Model")}
            name="model"
            defaultValue={printer?.model ?? "P2S"}
            required
            maxLength={100}
          />
          <Field
            label={t("Primer día que la tuviste", "First day you had it")}
            name="acquired_on"
            type="date"
            defaultValue={printer?.acquired_on ?? ""}
            max={today()}
            required
            hint={t(
              "Sirve para calcular cuándo tocan las revisiones.",
              "Used to work out when maintenance is due.",
            )}
          />
          {connected && (
            <div className="flex items-center justify-between gap-3 rounded-2xl bg-fondo px-4 py-2">
              <span>
                {t(
                  "Cuenta de Bambu Lab conectada",
                  "Bambu Lab account connected",
                )}
              </span>
              <button
                type="button"
                onClick={() => void disconnect()}
                className={buttonStyles.textDanger}
              >
                {t("Desconectar", "Disconnect")}
              </button>
            </div>
          )}
        </FormDialog>
      )}
    </>
  );
}
