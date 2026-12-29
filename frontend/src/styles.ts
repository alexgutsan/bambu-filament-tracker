// Clases de los botones, en un solo sitio para que todos sean iguales.
const base =
  "cursor-pointer rounded-full text-sm font-semibold transition active:scale-95 disabled:cursor-default disabled:opacity-60";

export const buttonStyles = {
  primary: `${base} bg-acento px-5 py-2.5 text-panel shadow-md shadow-acento/25 hover:-translate-y-0.5 hover:shadow-lg hover:shadow-acento/30`,
  danger: `${base} bg-error px-5 py-2.5 text-panel hover:bg-error/85`,
  secondary: `${base} bg-arena px-5 py-2.5 hover:bg-borde`,
  secondaryDanger: `${base} bg-error/10 px-5 py-2.5 text-error hover:bg-error/20`,
  text: `${base} -mx-2 px-2 py-2 text-acento hover:bg-fondo`,
  textDanger: `${base} px-4 py-2.5 text-error hover:bg-error/10`,
};

/** Tarjeta blanca con borde fino y sombra suave. */
export const cardStyle =
  "rounded-3xl border border-borde/70 bg-panel shadow-lg shadow-hueco/5";

/** Título de cada vista. */
export const titleStyle = "text-4xl font-extrabold tracking-tight sm:text-5xl";
