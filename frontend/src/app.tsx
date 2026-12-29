import { motion } from "motion/react";
import { useCallback, useEffect, useState } from "react";
import {
  api,
  type ColorToRestock,
  type ColorUse,
  type Job,
  type Printer,
  type Spool,
  type Summary,
} from "./api";
import { ColorRankings } from "./components/color-ranking";
import { JobsSection } from "./components/jobs-section";
import { Library } from "./components/library";
import { Navigation } from "./components/navigation";
import { PrinterButton } from "./components/printer-button";
import { RestockList } from "./components/restock-list";
import { SummaryPanel } from "./components/summary-panel";
import { buttonStyles, titleStyle } from "./styles";
import { useView } from "./view";

type Data = {
  printers: Printer[];
  spools: Spool[];
  jobs: Job[];
  summary: Summary;
  colors: ColorUse[];
  restock: ColorToRestock[];
  /** Si la cuenta de Bambu Lab está conectada. */
  connected: boolean;
};

/** Aplicación: carga los datos y muestra la cabecera y la vista elegida. */
export function App() {
  const [data, setData] = useState<Data>(); // undefined mientras carga
  const [error, setError] = useState("");
  const view = useView();

  // Pide todo al servidor. Se repite tras cada cambio, así la pantalla
  // siempre muestra lo que hay de verdad en la base de datos.
  const reload = useCallback(
    () =>
      Promise.all([
        api.listPrinters(),
        api.listSpools(),
        api.listJobs(),
        api.getSummary(),
        api.rankColors(),
        api.listRestock(),
        api.getBambuConnection(),
      ])
        .then(([printers, spools, jobs, summary, colors, restock, bambu]) => {
          const { connected } = bambu;
          setData({
            printers,
            spools,
            jobs,
            summary,
            colors,
            restock,
            connected,
          });
          setError("");
        })
        .catch((problem: Error) => setError(problem.message)),
    [],
  );

  // Primera carga, al abrir la página.
  useEffect(() => {
    void reload();
  }, [reload]);

  return (
    <div className="mx-auto max-w-6xl px-4 pb-28 sm:px-6">
      {/* Cabecera flotante. En el móvil no se desenfoca: ese efecto impediría
          que la navegación se quede fija abajo. */}
      <header className="z-20 flex items-center justify-between gap-3 py-4 sm:sticky sm:top-3 sm:my-3 sm:rounded-full sm:border sm:border-borde/70 sm:bg-panel/75 sm:p-2 sm:pl-4 sm:shadow-lg sm:shadow-hueco/5 sm:backdrop-blur-xl">
        <h1 className="flex items-center gap-2.5 text-lg font-extrabold tracking-tight whitespace-nowrap">
          <img src="/icon.svg" alt="" className="size-8" />
          <span className="sm:max-lg:sr-only">Bambu Tracker</span>
        </h1>
        {data && (
          <>
            <Navigation
              current={view}
              pendingJobs={
                data.jobs.filter((job) => job.stock_status === "pending").length
              }
            />
            {/* La v1 muestra una impresora; los datos ya admiten varias. */}
            <PrinterButton
              printer={data.printers[0]}
              connected={data.connected}
              onChange={reload}
            />
          </>
        )}
      </header>
      {error && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-4 pt-6"
        >
          <p className="text-error">{error}</p>
          <button onClick={reload} className={buttonStyles.secondary}>
            Reintentar
          </button>
        </div>
      )}
      {!data && !error && (
        <p className="py-24 text-center text-texto-suave">
          Cargando tus datos…
        </p>
      )}

      {data && (
        // key: al cambiar de vista, React crea otra y se repite la entrada.
        <motion.main
          key={view}
          className="pt-6 sm:pt-10"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, ease: "easeOut" }}
        >
          {view === "biblioteca" && (
            <Library
              spools={data.spools}
              colors={data.colors}
              restock={data.restock}
              onChange={reload}
            />
          )}
          {view === "estadisticas" && (
            <>
              <h2 className={titleStyle}>Estadísticas</h2>
              <div className="mt-8 mb-5 grid gap-5 md:grid-cols-[20rem_1fr]">
                <SummaryPanel summary={data.summary} />
                <RestockList colors={data.restock} />
              </div>
              <ColorRankings colors={data.colors} />
            </>
          )}
          {view === "trabajos" && (
            <JobsSection
              jobs={data.jobs}
              spools={data.spools}
              printer={data.printers[0]}
              connected={data.connected}
              onChange={reload}
            />
          )}
        </motion.main>
      )}
    </div>
  );
}
