import { useState } from "react";
import { api } from "../api";
import { buttonStyles } from "../styles";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";
import { LanguageSwitch } from "./language-switch";
import { t } from "../language";

/** Pie de página: guardar una copia de los datos, recuperarla y el idioma. */
export function BackupBar({ onChange }: { onChange: () => Promise<void> }) {
  const [restoring, setRestoring] = useState(false);
  const [file, setFile] = useState<File>();
  const [message, setMessage] = useState("");

  return (
    <footer className="mt-14 border-t border-borde pt-5 text-sm text-texto-suave">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-4">
        <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
          <p>
            {t(
              "Tus datos solo están en este ordenador.",
              "Your data is only on this computer.",
            )}
          </p>
          <div className="flex flex-wrap gap-x-6">
            {/* El navegador descarga el archivo que envía Python. */}
            <a href="/api/backup" download className={buttonStyles.text}>
              {t("Guardar una copia", "Save a backup")}
            </a>
            <button
              onClick={() => setRestoring(true)}
              className={buttonStyles.text}
            >
              {t("Restaurar una copia", "Restore a backup")}
            </button>
          </div>
        </div>
        <LanguageSwitch />
      </div>
      {message && (
        <p role="status" className="mt-2 break-words">
          {message}
        </p>
      )}

      {restoring && (
        <FormDialog
          title={t("Restaurar una copia", "Restore a backup")}
          submitLabel={t("Sustituir mis datos", "Replace my data")}
          danger
          onClose={() => setRestoring(false)}
          onSubmit={async () => {
            if (!file)
              throw new Error(
                t("Elige el archivo de la copia.", "Choose the backup file."),
              );
            const { previous } = await api.restoreBackup(file);
            await onChange();
            setMessage(
              t(
                `Copia restaurada. Lo que tenías antes está guardado en ${previous}, junto a la base de datos.`,
                `Backup restored. What you had before is saved in ${previous}, next to the database.`,
              ),
            );
          }}
        >
          <p className="text-base text-texto">
            {t(
              "Las bobinas, los trabajos y las revisiones de ahora se cambiarán por los de la copia. Antes se guardará una copia de lo que tienes.",
              "Your current spools, jobs and maintenance will be replaced with those in the backup. A copy of what you have now will be saved first.",
            )}
          </p>
          <Field
            label={t("Archivo de la copia", "Backup file")}
            name="file"
            type="file"
            accept=".db"
            onChange={(event) => setFile(event.target.files?.[0])}
            hint={t(
              "Se llama bambu-tracker, con la fecha en que lo guardaste.",
              "It is called bambu-tracker, with the date you saved it.",
            )}
            required
          />
          <p className="text-texto-suave">
            {t(
              "La cuenta de Bambu Lab no cambia: no se guarda en las copias.",
              "Your Bambu Lab account does not change: it is not stored in backups.",
            )}
          </p>
        </FormDialog>
      )}
    </footer>
  );
}
