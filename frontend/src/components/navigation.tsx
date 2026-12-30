import { motion } from "motion/react";
import { views, type View } from "../view";
import { Icon } from "./icon";
import { t } from "../language";

type NavigationProps = {
  current: View;
  pendingJobs: number;
  /** Revisiones de la impresora que ya tocan. */
  dueTasks: number;
};

/** Enlaces a las vistas: en la cabecera o, en el móvil, abajo. */
export function Navigation({
  current,
  pendingJobs,
  dueTasks,
}: NavigationProps) {
  // Número que avisa de algo pendiente en una vista, y qué significa.
  const badges: Partial<Record<View, { count: number; label: string }>> = {
    trabajos: { count: pendingJobs, label: t("sin descontar", "not deducted") },
    revisiones: { count: dueTasks, label: t("por hacer", "due") },
  };

  return (
    <motion.nav
      layoutRoot // Evita que la marca activa salte si la página se desplaza.
      aria-label={t("Vistas", "Views")}
      className="flex gap-1 rounded-full max-md:fixed max-md:inset-x-3 max-md:bottom-3 max-md:z-30 max-md:border max-md:border-borde max-md:bg-panel max-md:p-1.5 max-md:shadow-xl"
    >
      {views.map((view) => {
        const badge = badges[view.id];
        return (
          <a
            key={view.id}
            href={`#${view.id}`}
            aria-current={view.id === current ? "page" : undefined}
            className={`relative flex flex-1 items-center justify-center gap-2 rounded-full px-4 py-2.5 md:max-lg:px-3 text-sm font-semibold transition-colors max-md:flex-col max-md:gap-0.5 max-md:px-1 max-md:py-1.5 max-md:text-xs ${view.id === current ? "text-panel" : "text-texto-suave hover:text-texto"}`}
          >
            {view.id === current && (
              // layoutId: la marca se desliza de un enlace a otro.
              <motion.span
                layoutId="vista-activa"
                className="absolute inset-0 rounded-full bg-acento"
                transition={{ type: "spring", stiffness: 420, damping: 34 }}
              />
            )}
            {/* En pantallas medianas no caben los iconos y los nombres. */}
            <span className="relative md:max-lg:hidden">
              <Icon name={view.icon} />
            </span>
            <span className="relative">{view.label}</span>
            {badge && badge.count > 0 && (
              <span className="relative grid h-5 min-w-5 place-items-center rounded-full bg-arcilla px-1.5 text-xs text-texto tabular-nums max-md:absolute max-md:top-0.5 max-md:left-1/2 max-md:ml-2">
                {badge.count}
                <span className="sr-only"> {badge.label}</span>
              </span>
            )}
          </a>
        );
      })}
    </motion.nav>
  );
}
