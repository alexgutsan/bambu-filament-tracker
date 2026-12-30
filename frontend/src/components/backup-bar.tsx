import { useState } from "react";
import { api } from "../api";
import { buttonStyles } from "../styles";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

/** Pie de página para guardar una copia de los datos o recuperarla. */
export function BackupBar({ onChange }: { onChange: () => Promise<void> }) {
  const [restoring, setRestoring] = useState(false);
  const [file, setFile] = useState<File>();
  const [message, setMessage] = useState("");

  return (
    <footer className="mt-14 border-t border-borde pt-5 text-sm text-texto-suave">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
        <p>Tus datos solo están en este ordenador.</p>
        <div className="flex flex-wrap gap-x-6">
          {/* El navegador descarga el archivo que envía Python. */}
          <a href="/api/backup" download className={buttonStyles.text}>
            Guardar una copia
          </a>
          <button
            onClick={() => setRestoring(true)}
            className={buttonStyles.text}
          >
            Restaurar una copia
          </button>
        </div>
      </div>
      {message && (
        <p role="status" className="mt-2 break-words">
          {message}
        </p>
      )}

      {restoring && (
        <FormDialog
          title="Restaurar una copia"
          submitLabel="Sustituir mis datos"
          danger
          onClose={() => setRestoring(false)}
          onSubmit={async () => {
            if (!file) throw new Error("Elige el archivo de la copia.");
            const { previous } = await api.restoreBackup(file);
            await onChange();
            setMessage(
              `Copia restaurada. Lo que tenías antes está guardado en ${previous}, junto a la base de datos.`,
            );
          }}
        >
          <p className="text-base text-texto">
            Las bobinas, los trabajos y las revisiones de ahora se cambiarán por
            los de la copia. Antes se guardará una copia de lo que tienes.
          </p>
          <Field
            label="Archivo de la copia"
            name="file"
            type="file"
            accept=".db"
            onChange={(event) => setFile(event.target.files?.[0])}
            hint="Se llama bambu-tracker, con la fecha en que lo guardaste."
            required
          />
          <p className="text-texto-suave">
            La cuenta de Bambu Lab no cambia: no se guarda en las copias.
          </p>
        </FormDialog>
      )}
    </footer>
  );
}
