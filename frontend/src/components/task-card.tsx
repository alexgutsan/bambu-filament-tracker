import type { MaintenanceDone, MaintenanceTask } from "../api";
import { formatDay } from "../format";
import { buttonStyles, cardStyle } from "../styles";
import { GuideLink } from "./guide-link";

const statusView: Record<
  MaintenanceTask["status"],
  { text: string; style: string; bar: string }
> = {
  due: { text: "Toca hacerla", style: "bg-error text-panel", bar: "bg-error" },
  soon: { text: "Pronto", style: "bg-arcilla", bar: "bg-acento" },
  ok: { text: "Al día", style: "bg-salvia", bar: "bg-acento" },
};

/** Una revisión: cuándo toca, qué hay que hacer y su historial. */
export function TaskCard({
  task,
  countedFrom,
  onMark,
  onDelete,
}: {
  task: MaintenanceTask;
  countedFrom: string;
  onMark: () => void;
  onDelete: (done: MaintenanceDone) => void;
}) {
  const status = statusView[task.status];

  return (
    <article className={`${cardStyle} min-w-0 p-5 sm:p-6`}>
      <div className="flex items-start justify-between gap-3">
        <h3 className="min-w-0 text-lg leading-snug font-bold break-words">
          {task.name}
        </h3>
        <span
          className={`rounded-full px-3 py-1 text-sm font-medium whitespace-nowrap ${status.style}`}
        >
          {status.text}
        </span>
      </div>
      <p className="mt-3 text-xl font-extrabold">{task.remaining}</p>
      {/* Barra del plazo. El texto de arriba ya dice lo mismo. */}
      <div
        aria-hidden="true"
        className="mt-2 h-2 overflow-hidden rounded-full bg-arena"
      >
        <div
          className={`h-full rounded-full ${status.bar}`}
          style={{ width: `${Math.min(task.progress, 1) * 100}%` }}
        />
      </div>
      <p className="mt-3 text-sm text-texto-suave">{task.every}.</p>
      <p className="text-sm text-texto-suave">
        {task.history[0]
          ? `Última vez: ${formatDay(task.history[0].done_on)}.`
          : `Nunca marcada: se cuenta desde el ${formatDay(countedFrom)}.`}
      </p>

      <details className="mt-3">
        <summary className="cursor-pointer font-semibold text-acento">
          Qué hay que hacer
        </summary>
        <ol className="mt-2 list-decimal space-y-1.5 pl-5">
          {task.steps.map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ol>
      </details>

      {task.history.length > 0 && (
        <details className="mt-2">
          <summary className="cursor-pointer font-semibold text-acento">
            Historial ({task.history.length})
          </summary>
          <ul className="mt-1 divide-y divide-borde/60">
            {task.history.map((done) => (
              <li key={done.id} className="flex items-center justify-between">
                {formatDay(done.done_on)}
                <button
                  onClick={() => onDelete(done)}
                  aria-label={`Borrar la fecha ${formatDay(done.done_on)}`}
                  className={buttonStyles.textDanger}
                >
                  Borrar
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <GuideLink url={task.url}>Guía oficial</GuideLink>
        <button
          onClick={onMark}
          className={
            task.status === "due"
              ? buttonStyles.primary
              : buttonStyles.secondary
          }
        >
          Ya la he hecho
        </button>
      </div>
    </article>
  );
}
