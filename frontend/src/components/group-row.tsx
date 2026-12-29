import { useState } from "react";
import { api, type Job, type JobGroup, type Spool } from "../api";
import { formatDayRange, formatDuration, formatJobs } from "../format";
import { buttonStyles } from "../styles";
import { ExpandableRow } from "./expandable-row";
import { FormDialog } from "./form-dialog";
import { GroupForm } from "./group-form";
import { JobRow } from "./job-row";

type GroupRowProps = {
  group: JobGroup;
  /** Los trabajos del grupo, el más reciente primero. */
  members: Job[];
  /** Todos los trabajos, para poder añadir otros al grupo. */
  jobs: Job[];
  spools: Spool[];
  onChange: () => Promise<void>;
};

/** Un grupo en una línea, con sus totales. Al pulsarla salen sus trabajos. */
export function GroupRow({
  group,
  members,
  jobs,
  spools,
  onChange,
}: GroupRowProps) {
  const [open, setOpen] = useState<"edit" | "ungroup" | null>(null);
  const close = () => setOpen(null);

  const count = (test: (job: Job) => boolean) => members.filter(test).length;
  const pending = count((job) => job.stock_status === "pending");
  const unsuccessful = count((job) => job.result !== "success");
  // Un conjunto no repite: cada color sale una sola vez.
  const colors = new Set(
    members.flatMap((job) => job.usages.map((usage) => usage.color_hex)),
  );

  return (
    <ExpandableRow
      icon="layers"
      iconStyle="bg-arena"
      title={group.name}
      info={
        <>
          {formatJobs(members.length)}
          {unsuccessful > 0 && ` (${unsuccessful} sin éxito)`},{" "}
          {formatDayRange(members.at(-1)!.finished_at, members[0].finished_at)}
          {group.print_minutes !== null && (
            <span className="block">
              {formatDuration(group.print_minutes)} en total
            </span>
          )}
        </>
      }
      colors={[...colors]}
      grams={group.total_grams}
      cost={group.cost}
      status={
        pending > 0
          ? { text: `${pending} sin descontar`, style: "bg-arcilla" }
          : { text: "Al día", style: "bg-salvia" }
      }
    >
      <div className="grid gap-2 border-t border-borde bg-fondo/60 p-2 sm:p-3">
        {members.map((job) => (
          <JobRow key={job.id} job={job} spools={spools} onChange={onChange} />
        ))}
        <div className="flex flex-wrap justify-end gap-2 pt-1">
          <button
            onClick={() => setOpen("ungroup")}
            className={buttonStyles.textDanger}
          >
            Deshacer grupo
          </button>
          <button
            onClick={() => setOpen("edit")}
            className={buttonStyles.secondary}
          >
            Editar grupo
          </button>
        </div>
      </div>

      {open === "edit" && (
        <GroupForm
          group={group}
          jobs={jobs}
          onClose={close}
          onSaved={onChange}
        />
      )}
      {open === "ungroup" && (
        <FormDialog
          title={`Deshacer ${group.name}`}
          submitLabel="Deshacer grupo"
          onClose={close}
          onSubmit={async () => {
            await api.deleteJobGroup(group.id);
            await onChange();
          }}
        >
          <p>
            Sus trabajos volverán a la lista por separado. No se borra ninguno
            ni cambian los gramos de tus bobinas.
          </p>
        </FormDialog>
      )}
    </ExpandableRow>
  );
}
