import { MotionConfig } from "motion/react";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./app";
import "@fontsource-variable/bricolage-grotesque";
import "./index.css";

// Punto de entrada: coloca la aplicación dentro de <div id="root">.
// StrictMode ayuda a detectar errores mientras desarrollamos.
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    {/* "user" respeta a quien desactiva las animaciones en su sistema. */}
    <MotionConfig reducedMotion="user">
      <App />
    </MotionConfig>
  </StrictMode>,
);
