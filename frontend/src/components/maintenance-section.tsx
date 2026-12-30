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
import { GuideLink } from "./guide-link";
import { TaskCard } from "./task-card";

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
