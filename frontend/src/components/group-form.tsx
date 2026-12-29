import { useState } from "react";
import { api, type Job, type JobGroup } from "../api";
import { formatDayAndTime, formatGrams, formatJobs } from "../format";
import { ColorDot } from "./color-dot";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

type GroupFormProps = {
  /** El grupo que se edita; sin él, se crea uno. */
  group?: JobGroup;
  jobs: Job[];
  onClose: () => void;
  onSaved: () => Promise<void>;
};

/** Crea o edita un grupo: su nombre y qué trabajos lo forman. */
export function GroupForm({ group, jobs, onClose, onSaved }: GroupFormProps) {
  const isMember = (job: Job) =>
    group !== undefined && job.group_id === group.id;
  const [selected, setSelected] = useState(
    () => new Set(jobs.filter(isMember).map((job) => job.id)),
  );
  const [search, setSearch] = useState("");

  // Los de otros grupos no se pueden elegir. Primero, los que ya están en este.
  const available = [
    ...jobs.filter(isMember),
    ...jobs.filter((job) => job.group_id === null),
  ];
  const text = search.trim().toLowerCase();
  const found = available.filter((job) =>
    job.name.toLowerCase().includes(text),
  );

  function toggle(id: number) {
    // React solo se entera del cambio si recibe un conjunto nuevo.
    const next = new Set(selected);
    if (!next.delete(id)) next.add(id);
    setSelected(next);
  }

  return (
    <FormDialog
      title={group ? "Editar grupo" : "Agrupar trabajos"}
      submitLabel={group ? "Guardar grupo" : "Agrupar"}
      onClose={onClose}
      onSubmit={async (field) => {
        const data = { name: field("name"), job_ids: [...selected] };
        if (group) await api.updateJobGroup(group.id, data);
        else await api.createJobGroup(data);
        await onSaved();
      }}
    >
      <Field
        label="Nombre del conjunto"
        name="name"
        defaultValue={group?.name}
        placeholder="Lámpara del salón"
        required
        maxLength={100}
      />
      <Field
        label="Buscar trabajos"
        type="search"
        value={search}
        onChange={(event) => setSearch(event.target.value)}
        onKeyDown={(event) => {
          // Al buscar, Intro no debe guardar el grupo.
          if (event.key === "Enter") event.preventDefault();
        }}
      />
      <ul className="max-h-64 divide-y divide-borde/60 overflow-y-auto rounded-2xl border border-borde">
        {found.map((job) => (
          <li key={job.id}>
            <label className="flex cursor-pointer items-center gap-3 px-3 py-2.5 hover:bg-fondo">
              <input
                type="checkbox"
                checked={selected.has(job.id)}
                onChange={() => toggle(job.id)}
                className="size-4 shrink-0 accent-acento"
              />
              <span className="min-w-0 flex-1">
                <span className="block font-medium break-words">
                  {job.name}
                </span>
                <span className="block text-sm text-texto-suave">
                  {formatDayAndTime(job.finished_at)},{" "}
                  {formatGrams(job.total_grams)}
                  {job.result !== "success" && ", sin éxito"}
                </span>
              </span>
              <span className="flex gap-1">
                {job.usages.map((usage) => (
                  <ColorDot key={usage.id} color={usage.color_hex} />
                ))}
              </span>
            </label>
          </li>
        ))}
        {found.length === 0 && (
          <li className="px-3 py-6 text-center text-texto-suave">
            Ningún trabajo coincide.
          </li>
        )}
      </ul>
      <p className="text-sm text-texto-suave">
        {selected.size === 0
          ? "Elige al menos dos trabajos."
          : `Elegidos: ${formatJobs(selected.size)}.`}{" "}
        Agruparlos no cambia los gramos de tus bobinas.
      </p>
    </FormDialog>
  );
}
