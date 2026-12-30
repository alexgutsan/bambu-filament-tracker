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
import { t } from "../language";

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
      <section aria-label={t("Revisiones", "Maintenance")}>
        <h2 className={titleStyle}>{t("Revisiones", "Maintenance")}</h2>
        <p
          className={`${cardStyle} mt-8 px-6 py-14 text-center text-texto-suave`}
        >
          {t(
            "Configura tu impresora para ver cuándo le toca cada revisión.",
            "Set up your printer to see when each task is due.",
          )}
        </p>
      </section>
    );
  }

  const hours = formatNumber(maintenance.hours_per_day);
  const firstDay = formatDay(maintenance.counted_from);

  return (
    <section aria-label={t("Revisiones", "Maintenance")}>
      <h2 className={titleStyle}>{t("Revisiones", "Maintenance")}</h2>
      <p className="mt-2 max-w-3xl text-lg text-texto-suave">
        {maintenance.hours_per_day < 1
          ? t(
              "Últimamente imprimes menos de una hora al día.",
              "Lately you print less than an hour a day.",
            )
          : t(
              `Últimamente imprimes unas ${hours} h al día.`,
              `Lately you print about ${hours} h a day.`,
            )}{" "}
        {t(
          "Con ese uso se calculan los plazos que recomienda Bambu Lab.",
          "The intervals Bambu Lab recommends are worked out from that.",
        )}
      </p>

      <p className="mt-3 flex flex-wrap items-center gap-x-4 text-texto-suave">
        {printer.acquired_on
          ? `${t("Tienes la impresora desde el", "You have had the printer since")} ${formatDay(printer.acquired_on)}.`
          : t(
              `No sé desde cuándo tienes la impresora: cuento desde tu primer trabajo, el ${firstDay}.`,
              `I do not know when you got the printer: counting from your first job, on ${firstDay}.`,
            )}
        <button
          onClick={() => setEditingStart(true)}
          className={buttonStyles.text}
        >
          {printer.acquired_on
            ? t("Cambiar fecha", "Change date")
            : t("Poner la fecha", "Set the date")}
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
        {t(
          "Otras piezas no tienen un plazo fijo, como las correas (la impresora avisa si se aflojan) o la almohadilla que limpia la boquilla. Están en la",
          "Other parts have no fixed interval, such as the belts (the printer warns you if they get loose) or the pad that wipes the nozzle. They are in the",
        )}{" "}
        <GuideLink url={maintenance.guide_url}>
          {t("guía oficial", "official guide")}
        </GuideLink>
        .
      </p>

      {marking && (
        <FormDialog
          title={marking.name}
          submitLabel={t("Guardar", "Save")}
          onClose={() => setMarking(null)}
          onSubmit={async (field) => {
            await api.addMaintenance(printer.id, marking.id, field("done_on"));
            await onChange();
          }}
        >
          <p className="text-texto-suave">
            {t(
              "El plazo cuenta desde la última vez. También puedes apuntar fechas antiguas: quedan en el historial.",
              "The interval counts from the last time. You can also add older dates: they stay in the history.",
            )}
          </p>
          <Field
            label={t("Cuándo la hiciste", "When you did it")}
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
          title={t("Borrar del historial", "Delete from history")}
          submitLabel={t("Borrar", "Delete")}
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
            {t(
              "El plazo se volverá a calcular sin esta fecha.",
              "The interval will be recalculated without this date.",
            )}
          </p>
        </FormDialog>
      )}

      {editingStart && (
        <FormDialog
          title={t("Primer día con la impresora", "First day with the printer")}
          submitLabel={t("Guardar", "Save")}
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
            {t(
              "¿Desde qué día tienes la impresora? Las revisiones que nunca has hecho se contarán desde entonces.",
              "Since when have you had the printer? Tasks you have never done will be counted from then.",
            )}
          </p>
          <Field
            label={t("Fecha", "Date")}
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
