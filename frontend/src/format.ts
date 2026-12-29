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

const percent = new Intl.NumberFormat("es-ES", {
  style: "percent",
  maximumFractionDigits: 1,
});

/** Convierte una parte de 1 en porcentaje: 0.25 pasa a "25 %". */
export const formatShare = (value: number) => percent.format(value);
export const formatGrams = (value: string) =>
  `${number.format(Number(value))} g`;
export const formatJobs = (count: number) =>
  count === 1 ? "1 trabajo" : `${count} trabajos`;
export const formatSpools = (count: number) =>
  count === 1 ? "1 bobina" : `${count} bobinas`;
export const formatPrice = (value: string) => euros.format(Number(value));
// Se añade la hora local para que una fecha sin hora no cambie de día.
export const formatDay = (value: string) =>
  day.format(new Date(`${value}T00:00`));
export const formatDayAndTime = (value: string) =>
  dayAndTime.format(new Date(value));
