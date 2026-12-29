import { useState } from "react";
import {
  api,
  MissingGramsError,
  type Job,
  type Spool,
  type Usage,
} from "../api";
import { formatGrams } from "../format";
import { ColorDot } from "./color-dot";
import { FormDialog } from "./form-dialog";

type ApplyFormProps = {
  job: Job;
  spools: Spool[];
  onClose: () => void;
  onSaved: () => Promise<void>;
};

/** Propone una bobina solo si hay exactamente una con ese material y color. */
function suggestSpool(usage: Usage, spools: Spool[]): string {
  const matches = spools.filter(
    (spool) =>
      `${spool.material} ${spool.color_name}`.toLowerCase() ===
      usage.filament.toLowerCase(),
  );
  return matches.length === 1 ? String(matches[0].id) : "";
}

/** Elige de qué bobina sale cada filamento y descuenta el trabajo. */
export function ApplyForm({ job, spools, onClose, onSaved }: ApplyFormProps) {
  const available = spools.filter((spool) => !spool.is_archived);

  // Bobinas elegidas por consumo, en orden de uso: { 7: ["3", "5"] }.
  // Son textos porque así trabaja <select>; "" significa «sin elegir».
  const [chosen, setChosen] = useState<Record<number, string[]>>(() =>
    Object.fromEntries(
      job.usages.map((usage) => [usage.id, [suggestSpool(usage, available)]]),
    ),
  );

  function choose(usageId: number, position: number, spoolId: string) {
    setChosen({
      ...chosen,
      [usageId]: chosen[usageId].map((id, i) =>
        i === position ? spoolId : id,
      ),
    });
  }

  async function submit() {
    const spoolsByUsage = Object.fromEntries(
      Object.entries(chosen).map(([usageId, ids]) => [
        usageId,
        // Las bobinas añadidas que se dejan vacías no se envían.
        ids.filter(Boolean).map(Number),
      ]),
    );
    try {
      await api.applyJob(job.id, spoolsByUsage);
    } catch (problem) {
      // Python decide si faltan gramos. En ese caso ofrecemos otra bobina,
      // salvo que ya haya un hueco libre para elegirla.
      if (problem instanceof MissingGramsError) {
        const { usageId } = problem;
        setChosen((current) =>
          current[usageId].includes("")
            ? current
            : { ...current, [usageId]: [...current[usageId], ""] },
        );
      }
      throw problem; // FormDialog muestra el mensaje.
    }
    await onSaved();
  }

  return (
    <FormDialog
      title={`Descontar ${job.name}`}
      submitLabel="Descontar"
      onClose={onClose}
      onSubmit={submit}
    >
      <p className="text-texto-suave">
        {available.length > 0
          ? "Elige de qué bobina salió cada filamento."
          : "No tienes bobinas en uso. Añade una antes de descontar."}
      </p>
      {job.result !== "success" && (
        <p className="rounded-2xl bg-arcilla px-4 py-3 text-sm">
          Esta impresión no terminó. Los gramos pueden ser los de la pieza
          entera: si gastó menos, usa «Ajustar» después de descontar.
        </p>
      )}
      {job.usages.map((usage) => (
        <fieldset key={usage.id} className="grid gap-2">
          <legend className="mb-1 text-sm font-medium">
            <span className="flex items-center gap-2">
              <ColorDot color={usage.color_hex} />
              {usage.filament}, {formatGrams(usage.grams)}
            </span>
          </legend>
          {chosen[usage.id].map((spoolId, position) => (
            <select
              key={position}
              aria-label={
                position === 0
                  ? `Bobina de ${usage.filament}`
                  : `Bobina con la que continuó ${usage.filament}`
              }
              value={spoolId}
              onChange={(event) =>
                choose(usage.id, position, event.target.value)
              }
              required={position === 0}
              className="h-11 w-full rounded-xl border border-borde bg-fondo px-3"
            >
              <option value="">
                {position === 0
                  ? "Elige una bobina"
                  : "¿Con qué bobina continuaste?"}
              </option>
              {available
                // No ofrece las que ya están elegidas en otro hueco.
                .filter(
                  (spool) =>
                    String(spool.id) === spoolId ||
                    !chosen[usage.id].includes(String(spool.id)),
                )
                .map((spool) => (
                  <option key={spool.id} value={spool.id}>
                    {spool.material} {spool.color_name}, {spool.brand} (quedan{" "}
                    {formatGrams(spool.remaining_grams)})
                  </option>
                ))}
            </select>
          ))}
        </fieldset>
      ))}
    </FormDialog>
  );
}
