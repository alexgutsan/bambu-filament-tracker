import { useState } from "react";
import type { ColorToRestock, ColorUse, Spool } from "../api";
import { colorOrder } from "../color";
import { formatSpools } from "../format";
import { buttonStyles, titleStyle } from "../styles";
import { Icon } from "./icon";
import { Shelf } from "./shelf";
import { Spool3D } from "./spool-3d";
import { SpoolDetails } from "./spool-details";
import { SpoolForm } from "./spool-form";
import { t } from "../language";

/** Separa las bobinas por material: primero PLA y luego, de más a menos bobinas. */
function groupByMaterial(spools: Spool[]): [string, Spool[]][] {
  // En mayúsculas, para que "pla" y "PLA" vayan juntos.
  const groups = Map.groupBy(spools, (spool) => spool.material.toUpperCase());
  return [...groups].sort(
    ([nameA, a], [nameB, b]) =>
      // true cuenta como 1 y false como 0. Si una resta da 0, decide la siguiente.
      Number(nameB === "PLA") - Number(nameA === "PLA") ||
      b.length - a.length ||
      nameA.localeCompare(nameB),
  );
}

type LibraryProps = {
  spools: Spool[];
  colors: ColorUse[];
  restock: ColorToRestock[];
  onChange: () => Promise<void>;
};

/** Biblioteca: las estanterías y la ficha de la bobina que se elija. */
export function Library({ spools, colors, restock, onChange }: LibraryProps) {
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [adding, setAdding] = useState(false);
  const [showArchived, setShowArchived] = useState(false);

  const archivedCount = spools.filter((spool) => spool.is_archived).length;
  // Al recuperar la última archivada, se vuelve solo a la lista normal.
  const viewingArchived = showArchived && archivedCount > 0;
  const visible = spools
    .filter((spool) => spool.is_archived === viewingArchived)
    .sort((a, b) => colorOrder(a.color_hex) - colorOrder(b.color_hex));
  const groups = groupByMaterial(visible);
  // El primer mueble va a la izquierda y los demás, apilados a la derecha.
  const columns = [groups.slice(0, 1), groups.slice(1)].filter(
    (column) => column.length > 0,
  );
  // Si se archiva o elimina la elegida, deja de encontrarse y su ficha se cierra.
  const selected = visible.find((spool) => spool.id === selectedId);
  // Trabajos de cada color y colores que conviene reponer, para las etiquetas.
  const jobCounts = new Map(colors.map((c) => [c.color_key, c.job_count]));
  const lowColors = new Set(restock.map((c) => c.color_key));

  return (
    <section aria-label={t("Biblioteca de bobinas", "Spool library")}>
      <div className="mb-8 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className={titleStyle}>
            {viewingArchived
              ? t("Bobinas archivadas", "Archived spools")
              : t("Tu biblioteca", "Your library")}
          </h2>
          {visible.length > 0 && (
            <p className="mt-2 text-lg text-texto-suave">
              {formatSpools(visible.length)} {t("en", "in")}{" "}
              {groups.length === 1
                ? "1 material"
                : `${groups.length} ${t("materiales", "materials")}`}
            </p>
          )}
        </div>
        <div className="flex flex-wrap gap-2">
          {archivedCount > 0 && (
            <button
              onClick={() => setShowArchived(!viewingArchived)}
              className={buttonStyles.secondary}
            >
              {viewingArchived
                ? t("Ver bobinas en uso", "Show spools in use")
                : `${t("Ver archivadas", "Show archived")} (${archivedCount})`}
            </button>
          )}
          <button
            onClick={() => setAdding(true)}
            className={`${buttonStyles.primary} flex items-center gap-2`}
          >
            <Icon name="plus" />
            {t("Añadir bobina", "Add spool")}
          </button>
        </div>
      </div>

      {visible.length > 0 ? (
        // key repite la animación de entrada al cambiar de lista.
        <div
          key={String(viewingArchived)}
          // Con dos muebles, los dos miden lo mismo. Con más, cada uno su altura.
          className={`grid gap-x-6 gap-y-10 ${columns.length > 1 ? "lg:grid-cols-2" : ""} ${groups.length > 2 ? "items-start" : ""}`}
        >
          {columns.map((column) => (
            <div key={column[0][0]} className="flex min-w-0 flex-col gap-10">
              {column.map(([material, group]) => (
                <Shelf
                  key={material}
                  material={material}
                  spools={group}
                  jobCounts={jobCounts}
                  lowColors={lowColors}
                  onSelect={(spool) => setSelectedId(spool.id)}
                />
              ))}
            </div>
          ))}
        </div>
      ) : (
        <div className="rounded-3xl bg-arena px-4 py-12 text-center">
          <div className="flex justify-center">
            <Spool3D size={190} color="var(--acento)" level={0.7} tilt={-26} />
          </div>
          <p className="mt-6 text-2xl font-extrabold">
            {t("Tu biblioteca está vacía", "Your library is empty")}
          </p>
          <p className="mt-1 text-texto-suave">
            {t(
              "Añade tu primera bobina para verla aquí.",
              "Add your first spool to see it here.",
            )}
          </p>
        </div>
      )}

      {selected && (
        <SpoolDetails
          spool={selected}
          sameColor={visible
            .filter((spool) => spool.color_key === selected.color_key)
            .sort((a, b) => a.id - b.id)}
          onSelect={(spool) => setSelectedId(spool.id)}
          onClose={() => setSelectedId(null)}
          onChange={onChange}
        />
      )}
      {adding && (
        <SpoolForm
          onClose={() => setAdding(false)}
          onSaved={async () => {
            await onChange();
            setShowArchived(false); // Para que se vea la bobina nueva.
          }}
        />
      )}
    </section>
  );
}
