// Formato español para números y fechas.

const number = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 2 });
const oneDecimal = new Intl.NumberFormat("es-ES", {
  maximumFractionDigits: 1,
});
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
export const formatNumber = (value: number) => oneDecimal.format(value);
export const formatGrams = (value: string) =>
  `${number.format(Number(value))} g`;
export const formatJobs = (count: number) =>
  count === 1 ? "1 trabajo" : `${count} trabajos`;
export const formatSpools = (count: number) =>
  count === 1 ? "1 bobina" : `${count} bobinas`;
export const formatPrice = (value: string) => euros.format(Number(value));
/** La fecha de hoy como la piden los campos: 2026-12-29. "sv" usa ese formato. */
export const today = () => new Date().toLocaleDateString("sv");
// Se añade la hora local para que una fecha sin hora no cambie de día.
export const formatDay = (value: string) =>
  day.format(new Date(`${value}T00:00`));
export const formatDayAndTime = (value: string) =>
  dayAndTime.format(new Date(value));
/** Días entre dos fechas: "9–12 oct 2026". Si son el mismo día, solo ese. */
export const formatDayRange = (from: string, to: string) =>
  day.formatRange(new Date(from), new Date(to));
/** Convierte minutos en texto: 135 pasa a "2 h 15 min". */
export function formatDuration(minutes: number): string {
  if (minutes < 1) return "menos de 1 min";
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return [hours > 0 && `${hours} h`, rest > 0 && `${rest} min`]
    .filter(Boolean)
    .join(" ");
}
