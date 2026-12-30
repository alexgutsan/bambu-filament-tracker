import { t } from "../language";
/** Enlace a la wiki de Bambu Lab, que se abre en otra pestaña. */
export function GuideLink({
  url,
  children,
}: {
  url: string;
  children: string;
}) {
  return (
    <a
      href={url}
      target="_blank"
      rel="noreferrer" // La wiki no recibe la dirección de la aplicación.
      className="font-semibold text-acento underline underline-offset-4"
    >
      {children}
      <span className="sr-only">
        {" "}
        {t("(se abre en otra pestaña)", "(opens in a new tab)")}
      </span>
    </a>
  );
}
