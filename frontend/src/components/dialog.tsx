import { motion } from "motion/react";
import { useEffect, useId, useRef, type ReactNode } from "react";

type DialogProps = {
  title: string;
  onClose: () => void;
  children: ReactNode;
};

/**
 * Ventana sobre la página. Usa el elemento <dialog> del navegador, que ya
 * resuelve la tecla Escape y mantiene el teclado dentro de la ventana.
 */
export function Dialog({ title, onClose, children }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    if (!ref.current?.open) ref.current?.showModal();
  }, []);

  return (
    <motion.dialog
      ref={ref}
      aria-labelledby={titleId}
      onClose={(event) => {
        // React también avisa aquí cuando se cierra una ventana abierta dentro
        // de esta (el historial dentro de la ficha): ese aviso no es nuestro.
        if (event.target === event.currentTarget) onClose();
      }}
      initial={{ opacity: 0, y: 40, scale: 0.94 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ type: "spring", stiffness: 380, damping: 28 }}
      className="m-auto w-[min(32rem,calc(100%-2rem))] rounded-4xl border border-borde bg-panel p-7 text-texto shadow-2xl backdrop:bg-hueco/60 backdrop:backdrop-blur-md"
    >
      <h2 id={titleId} className="text-2xl font-extrabold tracking-tight">
        {title}
      </h2>
      {children}
    </motion.dialog>
  );
}
