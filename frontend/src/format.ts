// Formato español para números y fechas.

const number = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 2 });
const euros = new Intl.NumberFormat("es-ES", {
  style: "currency",
  currency: "EUR",
});
const day = new Intl.DateTimeFormat("es-ES", { dateStyle: "medium" });
const dayAndTime = new Intl.DateTimeFormat("es-ES", {
  dateStyle: "medium",
  timeStyle: "short",
});

export const formatGrams = (value: string) =>
  `${number.format(Number(value))} g`;
export const formatPrice = (value: string) => euros.format(Number(value));
// Se añade la hora local para que una fecha sin hora no cambie de día.
export const formatDay = (value: string) =>
  day.format(new Date(`${value}T00:00`));
export const formatDayAndTime = (value: string) =>
  dayAndTime.format(new Date(value));
