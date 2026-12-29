import { useCallback, useEffect, useState } from "react";
import { api, type Job, type Printer, type Spool } from "./api";
import { JobsSection } from "./components/jobs-section";
import { PrinterPanel } from "./components/printer-panel";
import { SpoolCard } from "./components/spool-card";
import { SpoolForm } from "./components/spool-form";
import { SpoolGraphic } from "./components/spool-graphic";
import { buttonStyles } from "./styles";

type Data = { printers: Printer[]; spools: Spool[]; jobs: Job[] };

/** Página principal: impresora, bobinas y trabajos. */
export function App() {
  const [data, setData] = useState<Data>(); // undefined mientras carga
  const [error, setError] = useState("");
  const [adding, setAdding] = useState(false);
  const [showArchived, setShowArchived] = useState(false);

  // Pide todo al servidor. Se repite tras cada cambio, así la pantalla
  // siempre muestra lo que hay de verdad en la base de datos.
  const reload = useCallback(
    () =>
      Promise.all([api.listPrinters(), api.listSpools(), api.listJobs()])
        .then(([printers, spools, jobs]) => {
          setData({ printers, spools, jobs });
          setError("");
        })
        .catch((problem: Error) => setError(problem.message)),
    [],
  );

  // Primera carga, al abrir la página.
  useEffect(() => {
    void reload();
  }, [reload]);

  const archivedCount = data?.spools.filter((s) => s.is_archived).length ?? 0;
  // Al recuperar la última archivada, se vuelve solo a la lista normal.
  const viewingArchived = showArchived && archivedCount > 0;
  const visible = data?.spools.filter((s) => s.is_archived === viewingArchived);

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 sm:py-12">
      <h1 className="text-3xl font-bold tracking-tight">Bambu Tracker</h1>

      {error && (
        <div
          role="alert"
          className="mt-6 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-error bg-panel px-5 py-4"
        >
          <p>{error}</p>
          <button onClick={reload} className={buttonStyles.secondary}>
            Reintentar
          </button>
        </div>
      )}
      {!data && !error && (
        <p className="mt-6 text-texto-suave">Cargando tus datos…</p>
      )}

      {data && visible && (
        <>
          <div className="mt-6">
            {/* La v1 muestra una impresora; los datos ya admiten varias. */}
            <PrinterPanel printer={data.printers[0]} onChange={reload} />
          </div>

          <section className="mt-10">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-xl font-semibold">
                {viewingArchived ? "Bobinas archivadas" : "Bobinas"}
              </h2>
              <div className="flex flex-wrap gap-2">
                {archivedCount > 0 && (
                  <button
                    onClick={() => setShowArchived(!viewingArchived)}
                    className={buttonStyles.secondary}
                  >
                    {viewingArchived
                      ? "Ver bobinas en uso"
                      : `Ver archivadas (${archivedCount})`}
                  </button>
                )}
                <button
                  onClick={() => setAdding(true)}
                  className={buttonStyles.primary}
                >
                  Añadir bobina
                </button>
              </div>
            </div>

            {visible.length === 0 ? (
              <div className="mt-4 rounded-xl border border-borde bg-panel px-6 py-12 text-center">
                <div className="mx-auto w-32">
                  <SpoolGraphic color="var(--acento)" level={0.7} />
                </div>
                <p className="mt-5 font-medium">No tienes bobinas en uso</p>
                <p className="text-texto-suave">
                  Añade una para empezar a controlar su filamento.
                </p>
              </div>
            ) : (
              <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {visible.map((spool) => (
                  <SpoolCard key={spool.id} spool={spool} onChange={reload} />
                ))}
              </div>
            )}
          </section>

          <JobsSection
            jobs={data.jobs}
            spools={data.spools}
            printer={data.printers[0]}
            onChange={reload}
          />
        </>
      )}

      {adding && (
        <SpoolForm
          onClose={() => setAdding(false)}
          onSaved={async () => {
            await reload();
            setShowArchived(false); // Para que se vea la bobina nueva.
          }}
        />
      )}
    </main>
  );
}
