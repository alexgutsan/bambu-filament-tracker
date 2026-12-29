import { ServerStatus } from "./components/server-status";
import { SpoolGraphic } from "./components/spool-graphic";

// Secciones que construiremos en los próximos pasos del plan.
const sections = [
  {
    title: "Bobinas",
    description: "Qué filamento tienes, cuánto te costó y cuánto queda.",
  },
  {
    title: "Trabajos",
    description: "Qué has impreso y cuánto se fue en pieza, purga y desecho.",
  },
  {
    title: "Impresora",
    description: "Los datos de tu P2S y el estado de su conexión.",
  },
];

/** Página de inicio. */
export function App() {
  return (
    <main className="mx-auto max-w-5xl px-6 py-12 sm:py-20">
      {/* Presentación: texto a la izquierda y bobina animada a la derecha. */}
      <section className="grid items-center gap-12 md:grid-cols-2">
        <div>
          <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
            Bambu Tracker
          </h1>
          <p className="mt-4 max-w-md text-lg text-texto-suave">
            Controla cuánto filamento te queda y en qué se gasta cada gramo.
          </p>
          <ServerStatus />
        </div>
        <SpoolGraphic color="var(--acento)" level={0.7} />
      </section>

      {/* Avance de las secciones. Aún no son enlaces porque no existen. */}
      <section className="mt-16">
        <h2 className="text-xl font-semibold">En construcción</h2>
        <ul className="mt-4 divide-y divide-borde rounded-xl border border-borde bg-panel">
          {sections.map((section) => (
            <li
              key={section.title}
              className="grid gap-1 px-5 py-4 sm:grid-cols-[8rem_1fr]"
            >
              <h3 className="font-medium">{section.title}</h3>
              <p className="text-texto-suave">{section.description}</p>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
