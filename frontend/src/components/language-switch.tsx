import { api } from "../api";
import { getLanguage, t, type Language } from "../language";

// Cada idioma se escribe en el suyo, para que lo reconozca quien lo habla.
const languages: { id: Language; name: string }[] = [
  { id: "es", name: "Español" },
  { id: "en", name: "English" },
];

/** Selector con los dos idiomas. El actual sale en oscuro. */
export function LanguageSwitch() {
  async function change(language: Language) {
    if (language === getLanguage()) return;
    await api.setLanguage(language);
    // Al recargar, todos los textos se crean de nuevo en el otro idioma.
    window.location.reload();
  }

  return (
    <div
      role="group"
      aria-label={t("Idioma", "Language")}
      className="flex rounded-full border border-borde bg-panel p-1"
    >
      {languages.map(({ id, name }) => (
        <button
          key={id}
          onClick={() => void change(id)}
          lang={id}
          aria-pressed={id === getLanguage()}
          className="cursor-pointer rounded-full px-3.5 py-1.5 font-semibold transition-colors hover:text-texto aria-pressed:cursor-default aria-pressed:bg-acento aria-pressed:text-panel"
        >
          {name}
        </button>
      ))}
    </div>
  );
}
