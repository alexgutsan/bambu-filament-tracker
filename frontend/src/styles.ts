// Clases de los botones, en un solo sitio para que todos sean iguales.
const base =
  "cursor-pointer rounded-lg text-sm font-medium transition-colors disabled:cursor-default disabled:opacity-60";

export const buttonStyles = {
  primary: `${base} bg-acento px-4 py-2.5 text-panel hover:bg-acento/85`,
  danger: `${base} bg-error px-4 py-2.5 text-panel hover:bg-error/85`,
  secondary: `${base} border border-borde bg-panel px-4 py-2.5 hover:bg-fondo`,
  text: `${base} -mx-2 px-2 py-2 text-acento hover:bg-fondo`,
  textDanger: `${base} -mx-2 px-2 py-2 text-error hover:bg-fondo`,
};
