import { useState, type ChangeEvent } from "react";
import { api, type Job, type Printer, type Spool } from "../api";
import { buttonStyles } from "../styles";
import { JobCard } from "./job-card";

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
    <section className="mt-12">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xl font-semibold">Trabajos</h2>
        {printer && (
          // El campo de archivo está oculto; la etiqueta hace de botón.
          <label
            className={`${buttonStyles.secondary} has-focus-visible:outline-2`}
          >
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
        <p className="mt-4 rounded-xl border border-borde bg-panel px-6 py-8 text-center text-texto-suave">
          {printer
            ? "Importa un archivo de trabajos para descontar su filamento."
            : "Configura tu impresora para poder importar trabajos."}
        </p>
      ) : (
        <div className="mt-4 grid gap-4">
          {jobs.map((job) => (
            <JobCard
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
