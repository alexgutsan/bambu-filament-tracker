import { MotionConfig, motion } from "motion/react";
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
    <MotionConfig reducedMotion="user">
      <motion.dialog
        ref={ref}
        aria-labelledby={titleId}
        onClose={onClose}
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2 }}
        className="m-auto w-[min(32rem,calc(100%-2rem))] rounded-xl bg-panel p-6 text-texto backdrop:bg-black/50"
      >
        <h2 id={titleId} className="text-xl font-semibold">
          {title}
        </h2>
        {children}
      </motion.dialog>
    </MotionConfig>
  );
}
