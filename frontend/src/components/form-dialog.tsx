import { useState, type FormEvent, type ReactNode } from "react";
import { buttonStyles } from "../styles";
import { Dialog } from "./dialog";
import { t } from "../language";

type FormDialogProps = {
  title: string;
  submitLabel: string;
  /** Botón rojo, para acciones que no se pueden deshacer. */
  danger?: boolean;
  /**
   * Recibe una función que da el texto de cada campo por su nombre. Al terminar
   * se cierra la ventana, salvo que devuelva "keep-open".
   */
  onSubmit: (field: (name: string) => string) => Promise<void | "keep-open">;
  onClose: () => void;
  children: ReactNode;
};

/** Ventana con un formulario. Se encarga de guardar, esperar y mostrar errores. */
export function FormDialog({
  title,
  submitLabel,
  danger = false,
  onSubmit,
  onClose,
  children,
}: FormDialogProps) {
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); // Evita que el navegador recargue la página.
    const data = new FormData(event.currentTarget);
    setSaving(true);
    setError("");
    try {
      const next = await onSubmit((name) =>
        String(data.get(name) ?? "").trim(),
      );
      if (next !== "keep-open") onClose();
    } catch (problem) {
      // La ventana sigue abierta: no se pierde lo que se había escrito.
      setError((problem as Error).message);
      setSaving(false);
    }
  }

  return (
    <Dialog title={title} onClose={onClose}>
      <form onSubmit={handleSubmit} className="mt-5 grid gap-4">
        {children}
        {error && (
          <p role="alert" className="text-error">
            {error}
          </p>
        )}
        <div className="mt-2 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className={buttonStyles.secondary}
          >
            {t("Cancelar", "Cancel")}
          </button>
          {/* Desactivado al guardar: un doble clic no crea dos bobinas. */}
          <button
            disabled={saving}
            className={danger ? buttonStyles.danger : buttonStyles.primary}
          >
            {saving ? t("Un momento…", "One moment…") : submitLabel}
          </button>
        </div>
      </form>
    </Dialog>
  );
}
