import { useState } from "react";
import { api, type Job, type JobGroup, type Printer, type Spool } from "../api";
import { formatJobs } from "../format";
import { buttonStyles, cardStyle, titleStyle } from "../styles";
import { ConnectDialog } from "./connect-dialog";
import { FormDialog } from "./form-dialog";
import { GroupForm } from "./group-form";
import { GroupRow } from "./group-row";
import { Icon } from "./icon";
import { JobRow } from "./job-row";
import { ManualJobForm } from "./manual-job-form";
import { t } from "../language";

// El historial entero puede tener cientos de trabajos: se muestran por tandas.
const BATCH = 30;

type JobsSectionProps = {
  jobs: Job[];
  groups: JobGroup[];
  spools: Spool[];
  printer: Printer | undefined;
  /** Si la cuenta de Bambu Lab está conectada. */
  connected: boolean;
  onChange: () => Promise<void>;
};

/** Lista de trabajos y botones para traerlos. */
export function JobsSection({
  jobs,
  groups,
  spools,
  printer,
  connected,
  onChange,
}: JobsSectionProps) {
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState<"connect" | "add" | "skip" | "group" | null>(
    null,
  );
  const [visible, setVisible] = useState(BATCH);
  const pending = jobs.filter((job) => job.stock_status === "pending").length;

  // Filas de la lista: un trabajo suelto o un grupo con los suyos. Los trabajos
  // vienen del más reciente al más antiguo, así que el grupo ocupa el sitio del
  // último que se imprimió.
  const rows = new Map<string, { group?: JobGroup; members: Job[] }>();
  for (const job of jobs) {
    const group = groups.find(({ id }) => id === job.group_id);
    const key = group ? `grupo-${group.id}` : `trabajo-${job.id}`;
    const row = rows.get(key);
    if (row) row.members.push(job);
    else rows.set(key, { group, members: [job] });
  }
  const canGroup = jobs.filter((job) => job.group_id === null).length > 1;

  async function bringJobs() {
    if (!printer) return;
    setMessage("");
    setError("");
    setBusy(true);
    try {
      const result = await api.importJobs(printer.id);
      let text = t(
        `Trabajos nuevos: ${result.created}. Ya estaban: ${result.already_imported}.`,
        `New jobs: ${result.created}. Already here: ${result.already_imported}.`,
      );
      if (result.left_out > 0) {
        text += t(
          ` Sin traer, por estar en curso o incompletos: ${result.left_out}.`,
          ` Not imported, because they are in progress or incomplete: ${result.left_out}.`,
        );
      }
      await onChange(); // Primero la lista y luego el mensaje.
      setMessage(text);
    } catch (problem) {
      setError((problem as Error).message);
      await onChange(); // Si el acceso ha caducado, hay que saberlo.
    }
    setBusy(false);
  }

  return (
    <section aria-label={t("Trabajos", "Jobs")}>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className={titleStyle}>{t("Trabajos", "Jobs")}</h2>
          {jobs.length > 0 && (
            <p className="mt-2 text-lg text-texto-suave">
              {pending > 0
                ? `${formatJobs(pending)} ${t("sin descontar", "not deducted")}`
                : t("Todo al día", "All up to date")}
            </p>
          )}
        </div>
        {printer && (
          <div className="flex flex-wrap items-center gap-2">
            {canGroup && (
              <button
                onClick={() => setOpen("group")}
                className={buttonStyles.secondary}
              >
                {t("Agrupar", "Group")}
              </button>
            )}
            <button
              onClick={() => setOpen("add")}
              className={buttonStyles.secondary}
            >
              {t("Añadir trabajo", "Add job")}
            </button>
            <button
              onClick={() =>
                connected ? void bringJobs() : setOpen("connect")
              }
              disabled={busy}
              className={`${buttonStyles.primary} flex items-center gap-2`}
            >
              <Icon name="download" />
              {busy
                ? t("Trayendo trabajos…", "Importing jobs…")
                : t("Traer de Bambu Lab", "Import from Bambu Lab")}
            </button>
          </div>
        )}
      </div>

      {jobs.length > 0 && (
        <p className="mt-4 max-w-3xl text-sm text-texto-suave">
          {t(
            "Si repites una impresión anterior pulsando en imprimir de nuevo, Bambu Lab no la cuenta como otro trabajo. Apúntala a mano: abre el trabajo y pulsa «Repeticiones».",
            "If you repeat an earlier print by pressing print again, Bambu Lab does not count it as another job. Add it by hand: open the job and choose “Repeats”.",
          )}
        </p>
      )}

      {message && (
        <p role="status" className="mt-3">
          {message}
        </p>
      )}
      {error && (
        <p role="alert" className="mt-3 text-error">
          {error}
        </p>
      )}

      {pending > 1 && (
        <div
          className={`${cardStyle} mt-6 flex flex-wrap items-center justify-between gap-3 px-6 py-4`}
        >
          <p className="min-w-0 flex-1 basis-72">
            {t(
              "¿Ya has apuntado lo que queda hoy en cada bobina? Entonces estos trabajos ya están contados y no hay que descontarlos.",
              "Have you already entered what is left on each spool today? Then these jobs are already counted and do not need deducting.",
            )}
          </p>
          <button
            onClick={() => setOpen("skip")}
            className={buttonStyles.secondary}
          >
            {t("Marcar todos como ya contados", "Mark all as already counted")}
          </button>
        </div>
      )}

      {jobs.length === 0 ? (
        <p
          className={`${cardStyle} mt-8 px-6 py-14 text-center text-texto-suave`}
        >
          {printer
            ? t(
                "Trae tu historial de Bambu Lab para ver aquí tus impresiones.",
                "Import your Bambu Lab history to see your prints here.",
              )
            : t(
                "Configura tu impresora para poder traer trabajos.",
                "Set up your printer to import jobs.",
              )}
        </p>
      ) : (
        <div className="mt-6 grid gap-3">
          {[...rows]
            .slice(0, visible)
            .map(([key, { group, members }]) =>
              group ? (
                <GroupRow
                  key={key}
                  group={group}
                  members={members}
                  jobs={jobs}
                  spools={spools}
                  onChange={onChange}
                />
              ) : (
                <JobRow
                  key={key}
                  job={members[0]}
                  spools={spools}
                  onChange={onChange}
                />
              ),
            )}
          {rows.size > visible && (
            <button
              onClick={() => setVisible(visible + BATCH)}
              className={`${buttonStyles.secondary} mt-3 justify-self-center`}
            >
              {t("Mostrar más", "Show more")} ({rows.size - visible})
            </button>
          )}
        </div>
      )}

      {open === "connect" && (
        <ConnectDialog
          onClose={() => setOpen(null)}
          onConnected={() => void bringJobs()}
        />
      )}
      {open === "group" && (
        <GroupForm
          jobs={jobs}
          onClose={() => setOpen(null)}
          onSaved={onChange}
        />
      )}
      {open === "add" && printer && (
        <ManualJobForm
          printer={printer}
          spools={spools}
          onClose={() => setOpen(null)}
          onSaved={onChange}
        />
      )}
      {open === "skip" && printer && (
        <FormDialog
          title={t("Marcar como ya contados", "Mark as already counted")}
          submitLabel={`${t("Marcar", "Mark")} ${formatJobs(pending)}`}
          onClose={() => setOpen(null)}
          onSubmit={async () => {
            await api.skipPendingJobs(printer.id);
            await onChange();
          }}
        >
          <p>
            {t(
              "Los gramos de tus bobinas no cambiarán. Estos trabajos contarán en las estadísticas, y podrás descontar cualquiera más adelante.",
              "The grams of your spools will not change. These jobs will count in the statistics, and you can deduct any of them later.",
            )}
          </p>
        </FormDialog>
      )}
    </section>
  );
}
