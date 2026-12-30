// Comunicación con el servidor de Python. Es el único archivo que usa fetch.

import { t, type Language } from "./language";

// Los gramos y precios llegan como texto ("812.50") para no perder decimales.
export type Printer = {
  id: number;
  name: string;
  model: string;
  /** Primer día con ella. null en las guardadas antes de pedir este dato. */
  acquired_on: string | null;
};

/** Lo que se envía al guardar una impresora: la fecha es obligatoria. */
export type PrinterData = { name: string; model: string; acquired_on: string };

export type SpoolDetails = {
  material: string;
  color_name: string;
  color_hex: string;
  brand: string;
  store: string | null;
  purchase_date: string | null;
  price: string | null;
  initial_grams: string;
};

export type Spool = SpoolDetails & {
  id: number;
  remaining_grams: string;
  is_archived: boolean;
  /** Igual en las bobinas del mismo material y color. */
  color_key: string;
  /** En cuántos trabajos descontados ha participado. */
  job_count: number;
};

export type Movement = {
  id: number;
  type: "initial" | "consumption" | "adjustment" | "reversal";
  delta_grams: string;
  note: string;
  created_at: string;
};

export type Usage = {
  id: number;
  /** El de las bobinas del mismo material y color, para proponerlas. */
  color_key: string;
  filament: string;
  color_hex: string | null;
  grams: string;
};

export type Job = {
  id: number;
  name: string;
  finished_at: string;
  /** Lo que tardó, o cuánto llevaba al fallar. null si no se sabe. */
  duration_minutes: number | null;
  result: "success" | "failed" | "cancelled";
  stock_status: "pending" | "applied" | "reverted" | "skipped";
  /** El grupo al que pertenece; null si va suelto. */
  group_id: number | null;
  /** Veces que se imprimió. Los gramos, el coste y el tiempo ya suman todas. */
  times: number;
  total_grams: string;
  /** Coste aproximado del filamento; null si ninguna bobina tiene precio. */
  cost: string | null;
  usages: Usage[];
  /** Lo que tiene descontado ahora mismo de cada bobina. */
  taken: { spool_name: string; grams: string }[];
};

/** Varias impresiones que forman una misma cosa, con la suma de todas. */
export type JobGroup = {
  id: number;
  name: string;
  total_grams: string;
  cost: string | null;
  /** null si no se sabe el tiempo de ninguna. */
  print_minutes: number | null;
};

/** Lo que se envía al guardar un grupo. */
export type JobGroupData = { name: string; job_ids: number[] };

export type Summary = {
  spool_count: number;
  remaining_grams: string;
  initial_grams: string;
  job_count: number;
  total_grams: string;
  /** Lo que costó ese filamento; null si ninguna bobina tiene precio. */
  money_spent: string | null;
  /** Lo pagado por las bobinas; null si ninguna tiene precio. */
  spools_price: string | null;
  print_minutes: number;
};

/** Un puesto del ranking de colores. */
export type ColorUse = {
  color_key: string;
  material: string;
  color_name: string;
  color_hex: string;
  job_count: number;
  total_grams: string;
};

/** Un color que conviene pedir. */
export type ColorToRestock = {
  color_key: string;
  material: string;
  color_name: string;
  color_hex: string;
  remaining_grams: string;
  job_count: number;
};

/** Una vez que se hizo una revisión. */
export type MaintenanceDone = { id: number; done_on: string };

/** Una revisión de la impresora. Python calcula cuándo toca. */
export type MaintenanceTask = {
  id: string;
  name: string;
  /** El plazo que recomienda Bambu Lab, en palabras. */
  every: string;
  steps: string[];
  url: string;
  /** Días en que se hizo, primero el más reciente. */
  history: MaintenanceDone[];
  /** Parte del plazo que ha pasado: 1 es que ya toca. */
  progress: number;
  status: "ok" | "soon" | "due";
  remaining: string;
};

export type Maintenance = {
  guide_url: string;
  hours_per_day: number;
  /** Desde cuándo cuenta una revisión que nunca se ha hecho. */
  counted_from: string;
  tasks: MaintenanceTask[];
};

/** Resultado de traer el historial de Bambu Lab. */
export type ImportResult = {
  created: number;
  already_imported: number;
  /** En curso o incompletos: no se han podido traer. */
  left_out: number;
};

/** Un trabajo escrito a mano, con las bobinas que gastó. */
export type ManualJob = {
  name: string;
  finished_at: string;
  usages: { spool_id: number; grams: string }[];
};

/** Error de Python: a las bobinas elegidas les faltan gramos. */
export class MissingGramsError extends Error {
  usageId: number;

  constructor(message: string, usageId: number) {
    super(message);
    this.usageId = usageId;
  }
}

/** Envía una petición y devuelve la respuesta, o un error con texto legible. */
async function request<T>(
  path: string,
  method = "GET",
  body?: object,
): Promise<T> {
  const isFile = body instanceof File;
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      // Un archivo se envía tal cual; lo demás, como JSON.
      headers:
        body && !isFile ? { "Content-Type": "application/json" } : undefined,
      body: isFile ? body : body && JSON.stringify(body),
    });
  } catch {
    throw new Error(
      t("No hay conexión con la aplicación.", "Cannot connect to the app."),
    );
  }
  // 204 significa «hecho» sin contenido, así que no hay nada que leer.
  if (response.status === 204) return undefined as T;
  if (response.ok) return response.json();

  // Nuestras reglas devuelven { detail: "mensaje" }. Un 422 es un dato con
  // formato incorrecto; el resto son fallos inesperados o el servidor parado.
  const error = await response.json().catch(() => null);
  if (typeof error?.usage_id === "number") {
    throw new MissingGramsError(error.detail, error.usage_id);
  }
  if (typeof error?.detail === "string") throw new Error(error.detail);
  if (response.status === 422) {
    throw new Error(
      t(
        "Hay algún dato no válido. Revisa el formulario.",
        "Some of the data is not valid. Check the form.",
      ),
    );
  }
  throw new Error(
    t(
      "El servidor de Python no responde. Comprueba que está abierto.",
      "The Python server is not responding. Check that it is running.",
    ),
  );
}

export const api = {
  getLanguage: () => request<{ language: Language }>("/language"),
  setLanguage: (language: Language) =>
    request<void>("/language", "PUT", { language }),

  getSummary: () => request<Summary>("/summary"),
  rankColors: () => request<ColorUse[]>("/summary/colors"),
  listRestock: () => request<ColorToRestock[]>("/summary/restock"),

  listPrinters: () => request<Printer[]>("/printers"),
  createPrinter: (data: PrinterData) =>
    request<Printer>("/printers", "POST", data),
  updatePrinter: (id: number, data: PrinterData) =>
    request<Printer>(`/printers/${id}`, "PUT", data),

  getMaintenance: (printerId: number) =>
    request<Maintenance>(`/printers/${printerId}/maintenance`),
  deleteMaintenance: (printerId: number, doneId: number) =>
    request<void>(`/printers/${printerId}/maintenance/${doneId}`, "DELETE"),
  addMaintenance: (printerId: number, taskId: string, doneOn: string) =>
    request<void>(`/printers/${printerId}/maintenance/${taskId}`, "POST", {
      done_on: doneOn,
    }),

  /** Cambia todos los datos por los de una copia. */
  restoreBackup: (file: File) =>
    request<{ previous: string }>("/backup", "POST", file),

  getBambuConnection: () => request<{ connected: boolean }>("/bambu"),
  sendBambuCode: (email: string) =>
    request<void>("/bambu/code", "POST", { email }),
  connectBambu: (email: string, code: string) =>
    request<void>("/bambu/login", "POST", { email, code }),
  disconnectBambu: () => request<void>("/bambu", "DELETE"),

  listSpools: () => request<Spool[]>("/spools"),
  createSpool: (data: SpoolDetails) => request<void>("/spools", "POST", data),
  updateSpool: (id: number, data: SpoolDetails) =>
    request<void>(`/spools/${id}`, "PUT", data),
  setArchived: (id: number, isArchived: boolean) =>
    request<void>(`/spools/${id}/archived`, "PUT", {
      is_archived: isArchived,
    }),
  correctGrams: (id: number, data: { actual_grams: string; reason: string }) =>
    request<void>(`/spools/${id}/corrections`, "POST", data),
  deleteSpool: (id: number, reason: string) =>
    // encodeURIComponent permite tildes, espacios y símbolos en la dirección.
    request<void>(
      `/spools/${id}?reason=${encodeURIComponent(reason)}`,
      "DELETE",
    ),
  listMovements: (id: number) => request<Movement[]>(`/spools/${id}/ledger`),

  listJobs: () => request<Job[]>("/jobs"),
  importJobs: (printerId: number) =>
    request<ImportResult>(`/printers/${printerId}/import`, "POST"),
  addJob: (printerId: number, job: ManualJob) =>
    request<void>(`/printers/${printerId}/jobs`, "POST", job),
  skipJob: (id: number) => request<void>(`/jobs/${id}/skip`, "POST"),
  listJobGroups: () => request<JobGroup[]>("/job-groups"),
  createJobGroup: (data: JobGroupData) =>
    request<void>("/job-groups", "POST", data),
  updateJobGroup: (id: number, data: JobGroupData) =>
    request<void>(`/job-groups/${id}`, "PUT", data),
  /** Deshace el grupo; sus trabajos no se borran. */
  deleteJobGroup: (id: number) => request<void>(`/job-groups/${id}`, "DELETE"),

  skipPendingJobs: (printerId: number) =>
    request<void>(`/printers/${printerId}/skip-pending`, "POST"),
  applyJob: (id: number, spoolsByUsage: Record<number, number[]>) =>
    request<void>(`/jobs/${id}/apply`, "POST", {
      spools_by_usage: spoolsByUsage,
    }),
  revertJob: (id: number, reason: string) =>
    request<void>(`/jobs/${id}/revert`, "POST", { reason }),
  deleteJob: (id: number, returnGrams: boolean) =>
    request<void>(`/jobs/${id}?return_grams=${returnGrams}`, "DELETE"),
  setJobTimes: (id: number, times: number) =>
    request<void>(`/jobs/${id}/times`, "PUT", { times }),
  adjustUsage: (id: number, data: { grams: string; reason: string }) =>
    request<void>(`/usages/${id}/adjustments`, "POST", data),
};
