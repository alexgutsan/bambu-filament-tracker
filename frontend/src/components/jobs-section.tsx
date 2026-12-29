import { useState, type ChangeEvent } from "react";
import { api, type Job, type Printer, type Spool } from "../api";
import { formatJobs } from "../format";
import { buttonStyles, cardStyle, titleStyle } from "../styles";
import { ConnectDialog } from "./connect-dialog";
import { FormDialog } from "./form-dialog";
import { Icon } from "./icon";
import { JobRow } from "./job-row";

// El historial entero puede tener cientos de trabajos: se muestran por tandas.
const BATCH = 30;

type JobsSectionProps = {
  jobs: Job[];
  spools: Spool[];
  printer: Printer | undefined;
  /** Si la cuenta de Bambu Lab está conectada. */
  connected: boolean;
  onChange: () => Promise<void>;
};

/** Lista de trabajos y botones para traerlos. */
export function JobsSection({
  jobs,
  spools,
  printer,
  connected,
  onChange,
}: JobsSectionProps) {
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState<"connect" | "skip" | null>(null);
  const [visible, setVisible] = useState(BATCH);
  const pending = jobs.filter((job) => job.stock_status === "pending").length;

  /** Trae trabajos de donde sea y cuenta el resultado. */
  async function bring(
    load: () => Promise<{
      created: number;
      already_imported: number;
      left_out?: number;
    }>,
  ) {
    setMessage("");
    setError("");
    setBusy(true);
    try {
      const result = await load();
      let text = `Trabajos nuevos: ${result.created}. Ya estaban: ${result.already_imported}.`;
      if (result.left_out) {
        text += ` Sin traer, por estar en curso o incompletos: ${result.left_out}.`;
      }
      setMessage(text);
    } catch (problem) {
      setError((problem as Error).message);
    }
    // También tras un error: si el acceso ha caducado, hay que saberlo.
    await onChange();
    setBusy(false);
  }

  const bringFromCloud = () =>
    printer && bring(() => api.importCloudJobs(printer.id));

  async function importFile(event: ChangeEvent<HTMLInputElement>) {
    const input = event.currentTarget;
    const file = input.files?.[0];
    if (!file || !printer) return;
    await bring(async () => api.importJobs(printer.id, await file.text()));
    input.value = ""; // Permite volver a elegir el mismo archivo.
  }

  return (
    <section aria-label="Trabajos">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className={titleStyle}>Trabajos</h2>
          {jobs.length > 0 && (
            <p className="mt-2 text-lg text-texto-suave">
              {pending > 0
                ? `${formatJobs(pending)} sin descontar`
                : "Todo al día"}
            </p>
          )}
        </div>
        {printer && (
          <div className="flex flex-wrap items-center gap-2">
            {/* El campo de archivo está oculto; la etiqueta hace de botón. */}
            <label
              className={`${buttonStyles.secondary} has-focus-visible:outline-2`}
            >
              Importar archivo
              <input
                type="file"
                accept=".json,application/json"
                onChange={importFile}
                disabled={busy}
                className="sr-only"
              />
            </label>
            <button
              onClick={() =>
                connected ? void bringFromCloud() : setOpen("connect")
              }
              disabled={busy}
              className={`${buttonStyles.primary} flex items-center gap-2`}
            >
              <Icon name="download" />
              {busy ? "Trayendo trabajos…" : "Traer de Bambu Lab"}
            </button>
          </div>
        )}
      </div>

      {message && (
        <p role="status" className="mt-3">
          {message}
        </p>
      )}
      {error && (
        <p role="alert" className="mt-3 text-error">
          {error}
        </p>
      )}

      {pending > 1 && (
        <div
          className={`${cardStyle} mt-6 flex flex-wrap items-center justify-between gap-3 px-6 py-4`}
        >
          <p className="min-w-0 flex-1 basis-72">
            ¿Ya has apuntado lo que queda hoy en cada bobina? Entonces estos
            trabajos ya están contados y no hay que descontarlos.
          </p>
          <button
            onClick={() => setOpen("skip")}
            className={buttonStyles.secondary}
          >
            Marcar todos como ya contados
          </button>
        </div>
      )}

      {jobs.length === 0 ? (
        <p
          className={`${cardStyle} mt-8 px-6 py-14 text-center text-texto-suave`}
        >
          {printer
            ? "Trae tu historial de Bambu Lab para ver aquí tus impresiones."
            : "Configura tu impresora para poder traer trabajos."}
        </p>
      ) : (
        <div className="mt-6 grid gap-3">
          {jobs.slice(0, visible).map((job) => (
            <JobRow
              key={job.id}
              job={job}
              spools={spools}
              onChange={onChange}
            />
          ))}
          {jobs.length > visible && (
            <button
              onClick={() => setVisible(visible + BATCH)}
              className={`${buttonStyles.secondary} mt-3 justify-self-center`}
            >
              Mostrar más ({jobs.length - visible})
            </button>
          )}
        </div>
      )}

      {open === "connect" && (
        <ConnectDialog
          onClose={() => setOpen(null)}
          onConnected={() => void bringFromCloud()}
        />
      )}
      {open === "skip" && printer && (
        <FormDialog
          title="Marcar como ya contados"
          submitLabel={`Marcar ${formatJobs(pending)}`}
          onClose={() => setOpen(null)}
          onSubmit={async () => {
            await api.skipPendingJobs(printer.id);
            await onChange();
          }}
        >
          <p>
            Los gramos de tus bobinas no cambiarán. Estos trabajos contarán en
            las estadísticas, y podrás descontar cualquiera más adelante.
          </p>
        </FormDialog>
      )}
    </section>
  );
}
