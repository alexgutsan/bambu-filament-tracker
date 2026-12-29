import { useState } from "react";
import {
  api,
  type Maintenance,
  type MaintenanceDone,
  type MaintenanceTask,
  type Printer,
} from "../api";
import { formatDay, formatNumber, today } from "../format";
import { buttonStyles, cardStyle, titleStyle } from "../styles";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

const statusView: Record<
  MaintenanceTask["status"],
  { text: string; style: string; bar: string }
> = {
  due: { text: "Toca hacerla", style: "bg-error text-panel", bar: "bg-error" },
  soon: { text: "Pronto", style: "bg-arcilla", bar: "bg-acento" },
  ok: { text: "Al día", style: "bg-salvia", bar: "bg-acento" },
};

/** Fecha del historial que se va a borrar, y de qué revisión es. */
type Deleting = { task: MaintenanceTask; done: MaintenanceDone };

type MaintenanceSectionProps = {
  printer: Printer | undefined;
  maintenance: Maintenance | null;
  onChange: () => Promise<void>;
};

/** Revisiones que recomienda Bambu Lab. Python decide cuándo toca cada una. */
export function MaintenanceSection({
  printer,
  maintenance,
  onChange,
}: MaintenanceSectionProps) {
  // Qué ventana está abierta: marcar una revisión, borrar una fecha o decir
  // desde cuándo se tiene la impresora.
  const [marking, setMarking] = useState<MaintenanceTask | null>(null);
  const [deleting, setDeleting] = useState<Deleting | null>(null);
  // Si falta la fecha, se pide nada más entrar.
  const [editingStart, setEditingStart] = useState(
    printer !== undefined && !printer.acquired_on,
  );

  if (!printer || !maintenance) {
    return (
      <section aria-label="Revisiones">
        <h2 className={titleStyle}>Revisiones</h2>
        <p
          className={`${cardStyle} mt-8 px-6 py-14 text-center text-texto-suave`}
        >
          Configura tu impresora para ver cuándo le toca cada revisión.
        </p>
      </section>
    );
  }

  return (
    <section aria-label="Revisiones">
      <h2 className={titleStyle}>Revisiones</h2>
      <p className="mt-2 max-w-3xl text-lg text-texto-suave">
        {maintenance.hours_per_day < 1
          ? "Últimamente imprimes menos de una hora al día."
          : `Últimamente imprimes unas ${formatNumber(maintenance.hours_per_day)} h al día.`}{" "}
        Con ese uso se calculan los plazos que recomienda Bambu Lab.
      </p>

      <p className="mt-3 flex flex-wrap items-center gap-x-4 text-texto-suave">
        {printer.acquired_on
          ? `Tienes la impresora desde el ${formatDay(printer.acquired_on)}.`
          : `No sé desde cuándo tienes la impresora: cuento desde tu primer trabajo, el ${formatDay(maintenance.counted_from)}.`}
        <button
          onClick={() => setEditingStart(true)}
          className={buttonStyles.text}
        >
          {printer.acquired_on ? "Cambiar fecha" : "Poner la fecha"}
        </button>
      </p>

      <div className="mt-6 grid items-start gap-4 lg:grid-cols-2">
        {maintenance.tasks.map((task) => (
          <TaskCard
            key={task.id}
            task={task}
            countedFrom={maintenance.counted_from}
            onMark={() => setMarking(task)}
            onDelete={(done) => setDeleting({ task, done })}
          />
        ))}
      </div>

      <p className="mt-6 text-texto-suave">
        Otras piezas no tienen un plazo fijo, como las correas (la impresora
        avisa si se aflojan) o la almohadilla que limpia la boquilla. Están en
        la <GuideLink url={maintenance.guide_url}>guía oficial</GuideLink>.
      </p>

      {marking && (
        <FormDialog
          title={marking.name}
          submitLabel="Guardar"
          onClose={() => setMarking(null)}
          onSubmit={async (field) => {
            await api.addMaintenance(printer.id, marking.id, field("done_on"));
            await onChange();
          }}
        >
          <p className="text-texto-suave">
            El plazo cuenta desde la última vez. También puedes apuntar fechas
            antiguas: quedan en el historial.
          </p>
          <Field
            label="Cuándo la hiciste"
            name="done_on"
            type="date"
            defaultValue={today()}
            max={today()}
            required
          />
        </FormDialog>
      )}

      {deleting && (
        <FormDialog
          title="Borrar del historial"
          submitLabel="Borrar"
          danger
          onClose={() => setDeleting(null)}
          onSubmit={async () => {
            await api.deleteMaintenance(printer.id, deleting.done.id);
            await onChange();
          }}
        >
          <p>
            {deleting.task.name}, {formatDay(deleting.done.done_on)}.
          </p>
          <p className="text-texto-suave">
            El plazo se volverá a calcular sin esta fecha.
          </p>
        </FormDialog>
      )}

      {editingStart && (
        <FormDialog
          title="Primer día con la impresora"
          submitLabel="Guardar"
          onClose={() => setEditingStart(false)}
          onSubmit={async (field) => {
            await api.updatePrinter(printer.id, {
              name: printer.name,
              model: printer.model,
              acquired_on: field("acquired_on"),
            });
            await onChange();
          }}
        >
          <p className="text-texto-suave">
            ¿Desde qué día tienes la impresora? Las revisiones que nunca has
            hecho se contarán desde entonces.
          </p>
          <Field
            label="Fecha"
            name="acquired_on"
            type="date"
            defaultValue={printer.acquired_on ?? ""}
            max={today()}
            required
          />
        </FormDialog>
      )}
    </section>
  );
}

function TaskCard({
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

/** Enlace a la wiki de Bambu Lab, que se abre en otra pestaña. */
function GuideLink({ url, children }: { url: string; children: string }) {
  return (
    <a
      href={url}
      target="_blank"
      rel="noreferrer" // La wiki no recibe la dirección de la aplicación.
      className="font-semibold text-acento underline underline-offset-4"
    >
      {children}
      <span className="sr-only"> (se abre en otra pestaña)</span>
    </a>
  );
}
