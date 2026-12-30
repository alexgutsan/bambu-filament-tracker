// Idioma de la interfaz. Cada texto se escribe con sus dos versiones juntas:
// t("Bobina", "Spool"). Python guarda el idioma elegido, porque la ventana del
// programa no recuerda nada al cerrarse.

export type Language = "es" | "en";

let current: Language = "es";

export const getLanguage = () => current;

/** Se llama una sola vez, antes de cargar la aplicación (ver main.tsx). */
export function startLanguage(language: Language) {
  current = language;
  document.documentElement.lang = language;
}

/** El texto en el idioma actual. */
export const t = (spanish: string, english: string) =>
  current === "en" ? english : spanish;
