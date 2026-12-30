import { MotionConfig } from "motion/react";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { api } from "./api";
import { startLanguage, type Language } from "./language";
import "@fontsource-variable/bricolage-grotesque";
import "./index.css";

/** Pide el idioma a Python. Si no responde, se usa el del navegador. */
async function readLanguage(): Promise<Language> {
  try {
    return (await api.getLanguage()).language;
  } catch {
    return navigator.language.startsWith("es") ? "es" : "en";
  }
}

// Punto de entrada: primero el idioma y después la aplicación. App se importa
// aquí, y no arriba, porque sus textos fijos se traducen al cargarla.
startLanguage(await readLanguage());
const { App } = await import("./app");

// Coloca la aplicación dentro de <div id="root">.
// StrictMode ayuda a detectar errores mientras desarrollamos.
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    {/* "user" respeta a quien desactiva las animaciones en su sistema. */}
    <MotionConfig reducedMotion="user">
      <App />
    </MotionConfig>
  </StrictMode>,
);
