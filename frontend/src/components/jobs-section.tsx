import { useState, type ChangeEvent } from "react";
import { api, type Job, type Printer, type Spool } from "../api";
import { formatJobs } from "../format";
import { buttonStyles, cardStyle, titleStyle } from "../styles";
import { Icon } from "./icon";
import { JobRow } from "./job-row";

type JobsSectionProps = {
  jobs: Job[];
  spools: Spool[];
  printer: Printer | undefined;
  onChange: () => Promise<void>;
};

/** Lista de trabajos y botón para importarlos. */
export function JobsSection({
  jobs,
  spools,
  printer,
  onChange,
}: JobsSectionProps) {
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const pending = jobs.filter((job) => job.stock_status === "pending").length;

  async function importFile(event: ChangeEvent<HTMLInputElement>) {
    const input = event.currentTarget;
    const file = input.files?.[0];
    if (!file || !printer) return;
    setMessage("");
    setError("");
    try {
      const result = await api.importJobs(printer.id, await file.text());
      setMessage(
        `Trabajos nuevos: ${result.created}. Ya estaban: ${result.already_imported}.`,
      );
      await onChange();
    } catch (problem) {
      setError((problem as Error).message);
    }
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
          // El campo de archivo está oculto; la etiqueta hace de botón.
          <label
            className={`${buttonStyles.primary} flex items-center gap-2 has-focus-visible:outline-2`}
          >
            <Icon name="upload" />
            Importar trabajos
            <input
              type="file"
              accept=".json,application/json"
              onChange={importFile}
              className="sr-only"
            />
          </label>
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

      {jobs.length === 0 ? (
        <p
          className={`${cardStyle} mt-8 px-6 py-14 text-center text-texto-suave`}
        >
          {printer
            ? "Importa un archivo de trabajos para descontar su filamento."
            : "Configura tu impresora para poder importar trabajos."}
        </p>
      ) : (
        <div className="mt-8 grid gap-3">
          {jobs.map((job) => (
            <JobRow
              key={job.id}
              job={job}
              spools={spools}
              onChange={onChange}
            />
          ))}
        </div>
      )}
    </section>
  );
}
