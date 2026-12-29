import { useState } from "react";
import { api } from "../api";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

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
        title="Conectar con Bambu Lab"
        submitLabel="Enviarme el código"
        onClose={onClose}
        onSubmit={async (field) => {
          await api.sendBambuCode(field("email"));
          setEmail(field("email"));
          return "keep-open";
        }}
      >
        <p className="text-texto-suave">
          Bambu Lab te enviará un código por correo. No hace falta tu
          contraseña.
        </p>
        <Field
          label="Correo de tu cuenta"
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
      title="Escribe el código"
      submitLabel="Conectar"
      onClose={onClose}
      onSubmit={async (field) => {
        await api.connectBambu(email, field("code"));
        onConnected();
      }}
    >
      <p className="text-texto-suave">
        Lo hemos pedido para {email}. Puede tardar un minuto; mira también en el
        correo no deseado.
      </p>
      <Field
        label="Código"
        name="code"
        inputMode="numeric"
        autoComplete="one-time-code"
        autoFocus
        required
        maxLength={20}
        hint="El acceso se guarda cifrado en Windows y dura unos tres meses."
      />
    </FormDialog>
  );
}
