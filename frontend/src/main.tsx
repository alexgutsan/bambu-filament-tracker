import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./app";
import "./index.css";

// Punto de entrada: coloca la aplicación dentro de <div id="root">.
// StrictMode ayuda a detectar errores mientras desarrollamos.
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
