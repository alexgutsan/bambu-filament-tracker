import { useState } from "react";
import { api } from "../api";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";
import { t } from "../language";

type ConnectDialogProps = {
  onClose: () => void;
  /** Se llama cuando la cuenta ya está conectada. */
  onConnected: () => void;
};

/** Conecta la cuenta de Bambu Lab en dos pasos: el correo y el código recibido. */
export function ConnectDialog({ onClose, onConnected }: ConnectDialogProps) {
  // Solo está en memoria: se olvida al cerrar la ventana.
  const [email, setEmail] = useState("");

  // key: al cambiar de paso, React crea otra ventana con sus campos vacíos.
  if (!email) {
    return (
      <FormDialog
        key="email"
        title={t("Conectar con Bambu Lab", "Connect to Bambu Lab")}
        submitLabel={t("Enviarme el código", "Send me the code")}
        onClose={onClose}
        onSubmit={async (field) => {
          await api.sendBambuCode(field("email"));
          setEmail(field("email"));
          return "keep-open";
        }}
      >
        <p className="text-texto-suave">
          {t(
            "Bambu Lab te enviará un código por correo. No hace falta tu contraseña.",
            "Bambu Lab will email you a code. Your password is not needed.",
          )}
        </p>
        <Field
          label={t("Correo de tu cuenta", "Your account email")}
          name="email"
          type="email"
          autoComplete="email"
          autoFocus
          required
          maxLength={200}
        />
      </FormDialog>
    );
  }

  return (
    <FormDialog
      key="code"
      title={t("Escribe el código", "Enter the code")}
      submitLabel={t("Conectar", "Connect")}
      onClose={onClose}
      onSubmit={async (field) => {
        await api.connectBambu(email, field("code"));
        onConnected();
      }}
    >
      <p className="text-texto-suave">
        {t(
          `Lo hemos pedido para ${email}. Puede tardar un minuto; mira también en el correo no deseado.`,
          `We requested it for ${email}. It may take a minute; check your spam folder too.`,
        )}
      </p>
      <Field
        label={t("Código", "Code")}
        name="code"
        inputMode="numeric"
        autoComplete="one-time-code"
        autoFocus
        required
        maxLength={20}
        hint={t(
          "El acceso se guarda cifrado en Windows y dura unos tres meses.",
          "Access is stored encrypted in Windows and lasts about three months.",
        )}
      />
    </FormDialog>
  );
}
