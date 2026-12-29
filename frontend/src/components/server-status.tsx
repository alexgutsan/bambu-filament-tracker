import { useEffect, useState } from "react";

type Status = "checking" | "online" | "offline";

// Texto y color del punto para cada estado posible.
const statusView: Record<Status, { text: string; dot: string }> = {
  checking: { text: "Comprobando el servidor…", dot: "bg-borde" },
  online: { text: "Servidor de Python conectado", dot: "bg-acento" },
  offline: {
    text: "Sin conexión con el servidor de Python. Arráncalo y recarga la página.",
    dot: "bg-red-600",
  },
};

/** Pregunta al servidor si está en marcha y muestra el resultado. */
export function ServerStatus() {
  // useState guarda un valor; al cambiarlo, React vuelve a dibujar.
  const [status, setStatus] = useState<Status>("checking");

  // useEffect con [] se ejecuta cuando el componente aparece en pantalla.
  useEffect(() => {
    fetch("/api/health")
      .then((response) => setStatus(response.ok ? "online" : "offline"))
      .catch(() => setStatus("offline"));
  }, []);

  const { text, dot } = statusView[status];

  return (
    // role="status" hace que los lectores de pantalla anuncien el cambio.
    <p role="status" className="mt-6 flex items-center gap-2 text-sm">
      <span className={`size-2.5 shrink-0 rounded-full ${dot}`} />
      {text}
    </p>
  );
}
