import { useEffect, useState } from "react";
import type { IconName } from "./components/icon";

// Cada vista tiene su dirección: http://localhost:3000/#trabajos
export const views = [
  { id: "biblioteca", label: "Biblioteca", icon: "shelf" },
  { id: "estadisticas", label: "Estadísticas", icon: "chart" },
  { id: "trabajos", label: "Trabajos", icon: "jobs" },
  { id: "revisiones", label: "Revisiones", icon: "wrench" },
] as const satisfies { id: string; label: string; icon: IconName }[];

export type View = (typeof views)[number]["id"];

/** Vista que indica la dirección. Si no indica ninguna, la biblioteca. */
function readView(): View {
  return (
    views.find((view) => `#${view.id}` === window.location.hash)?.id ??
    "biblioteca"
  );
}

/** Vista actual. Cambia al pulsar un enlace o el botón Atrás del navegador. */
export function useView(): View {
  const [view, setView] = useState(readView);

  useEffect(() => {
    function update() {
      setView(readView());
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);

  return view;
}
