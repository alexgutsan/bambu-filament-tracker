import { api, type Spool } from "../api";
import { Field } from "./field";
import { FormDialog } from "./form-dialog";

const MATERIALS = ["PLA", "PETG", "ABS", "ASA", "TPU", "PA", "PC", "PVA"];

type SpoolFormProps = {
  /** La bobina que se edita. Sin ella, el formulario crea una nueva. */
  spool?: Spool;
  onClose: () => void;
  onSaved: () => Promise<void>;
};

/** Formulario para añadir o editar una bobina. */
export function SpoolForm({ spool, onClose, onSaved }: SpoolFormProps) {
  return (
    <FormDialog
      title={spool ? "Editar bobina" : "Añadir bobina"}
      submitLabel={spool ? "Guardar cambios" : "Añadir bobina"}
      onClose={onClose}
      onSubmit={async (field) => {
        const details = {
          material: field("material"),
          color_name: field("color_name"),
          color_hex: field("color_hex"),
          brand: field("brand"),
          // Un campo opcional vacío se envía como null: «sin dato».
          store: field("store") || null,
          purchase_date: field("purchase_date") || null,
          price: field("price") || null,
          initial_grams: field("initial_grams"),
        };
        if (spool) await api.updateSpool(spool.id, details);
        else await api.createSpool(details);
        await onSaved();
      }}
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <Field
          label="Material"
          name="material"
          list="materials"
          defaultValue={spool?.material}
          required
          maxLength={100}
        />
        {/* Sugerencias: también se puede escribir otro material. */}
        <datalist id="materials">
          {MATERIALS.map((material) => (
            <option key={material} value={material} />
          ))}
        </datalist>
        <Field
          label="Marca"
          name="brand"
          defaultValue={spool?.brand ?? "Bambu Lab"}
          required
          maxLength={100}
        />
        <Field
          label="Nombre del color"
          name="color_name"
          defaultValue={spool?.color_name}
          required
          maxLength={100}
        />
        <Field
          label="Muestra del color"
          name="color_hex"
          type="color"
          defaultValue={spool?.color_hex ?? "#1a1a1a"}
        />
        <Field
          label={spool ? "Gramos iniciales" : "Gramos de filamento"}
          name="initial_grams"
          type="number"
          min="0.01"
          max="100000"
          step="0.01"
          defaultValue={spool?.initial_grams ?? "1000"}
          hint={
            spool
              ? "Si los cambias, lo que queda variará en la misma cantidad."
              : "Sin contar el peso del carrete."
          }
          required
          className="sm:col-span-2"
        />
        <Field
          label="Tienda (opcional)"
          name="store"
          defaultValue={spool?.store ?? ""}
          maxLength={100}
          className="sm:col-span-2"
        />
        <Field
          label="Fecha de compra (opcional)"
          name="purchase_date"
          type="date"
          defaultValue={spool?.purchase_date ?? ""}
        />
        <Field
          label="Precio en euros (opcional)"
          name="price"
          type="number"
          min="0"
          max="100000"
          step="0.01"
          defaultValue={spool?.price ?? ""}
        />
      </div>
    </FormDialog>
  );
}
