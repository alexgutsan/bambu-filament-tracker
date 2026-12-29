// Comunicación con el servidor de Python. Es el único archivo que usa fetch.

// Los gramos y precios llegan como texto ("812.50") para no perder decimales.
export type Printer = {
  id: number;
  name: string;
  model: string;
  connection_mode: string;
};

export type SpoolDetails = {
  material: string;
  color_name: string;
  color_hex: string;
  brand: string;
  store: string | null;
  purchase_date: string | null;
  price: string | null;
};

export type Spool = SpoolDetails & {
  id: number;
  initial_grams: string;
  remaining_grams: string;
  is_archived: boolean;
};

export type Movement = {
  id: number;
  type: "initial" | "consumption" | "adjustment" | "reversal";
  delta_grams: string;
  note: string;
  created_at: string;
};

/** Envía una petición y devuelve la respuesta, o un error con texto legible. */
async function request<T>(
  path: string,
  method = "GET",
  body?: object,
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error("No hay conexión con la aplicación.");
  }
  if (response.ok) return response.json();

  // Nuestras reglas devuelven { detail: "mensaje" }. Un 422 es un dato con
  // formato incorrecto; el resto son fallos inesperados o el servidor parado.
  const error = await response.json().catch(() => null);
  if (typeof error?.detail === "string") throw new Error(error.detail);
  if (response.status === 422) {
    throw new Error("Hay algún dato no válido. Revisa el formulario.");
  }
  throw new Error(
    "El servidor de Python no responde. Comprueba que está abierto.",
  );
}

export const api = {
  listPrinters: () => request<Printer[]>("/printers"),
  createPrinter: (data: { name: string; model: string }) =>
    request<Printer>("/printers", "POST", data),
  updatePrinter: (id: number, data: { name: string; model: string }) =>
    request<Printer>(`/printers/${id}`, "PUT", data),

  listSpools: () => request<Spool[]>("/spools"),
  createSpool: (data: SpoolDetails & { initial_grams: string }) =>
    request<Spool>("/spools", "POST", data),
  updateSpool: (id: number, data: SpoolDetails) =>
    request<Spool>(`/spools/${id}`, "PUT", data),
  setArchived: (id: number, isArchived: boolean) =>
    request<Spool>(`/spools/${id}/archived`, "PUT", {
      is_archived: isArchived,
    }),
  correctGrams: (id: number, data: { actual_grams: string; reason: string }) =>
    request<Spool>(`/spools/${id}/corrections`, "POST", data),
  listMovements: (id: number) => request<Movement[]>(`/spools/${id}/ledger`),
};
