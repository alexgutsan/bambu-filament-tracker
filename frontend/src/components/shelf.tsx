import {
  animate,
  motion,
  useMotionValue,
  useReducedMotion,
} from "motion/react";
import type { Spool } from "../api";
import { formatGrams, formatJobs } from "../format";
import { Spool3D } from "./spool-3d";

/** Lo llena que está una bobina: de 0 a 1. */
const spoolLevel = (spool: Spool) =>
  Number(spool.remaining_grams) / Number(spool.initial_grams);

/**
 * Junta las bobinas del mismo color. En cada grupo va primero la menos
 * llena: suele ser la que se está gastando.
 */
function groupByColor(spools: Spool[]): Spool[][] {
  const groups = new Map<string, Spool[]>();
  for (const spool of spools) {
    groups.set(spool.color_key, [
      ...(groups.get(spool.color_key) ?? []),
      spool,
    ]);
  }
  return [...groups.values()].map((group) =>
    group.sort((a, b) => spoolLevel(a) - spoolLevel(b)),
  );
}

/** Gramos que suman varias bobinas, ya escritos: "1420 g". */
const totalGrams = (spools: Spool[]) =>
  formatGrams(
    String(spools.reduce((sum, s) => sum + Number(s.remaining_grams), 0)),
  );

type ShelfProps = {
  material: string;
  spools: Spool[];
  /** Trabajos de cada color, por su color_key. */
  jobCounts: Map<string, number>;
  /** Colores que conviene reponer, por su color_key. */
  lowColors: Set<string>;
  onSelect: (spool: Spool) => void;
};

/**
 * Mueble de un material: tablero superior con su nombre, laterales, baldas con
 * 4 o 5 bobinas, zócalo y patas. Las medidas de las baldas están en index.css.
 */
export function Shelf({
  material,
  spools,
  jobCounts,
  lowColors,
  onSelect,
}: ShelfProps) {
  const count = spools.length === 1 ? "1 bobina" : `${spools.length} bobinas`;

  return (
    <section
      aria-label={`Estantería de ${material}`}
      // Van de dos en dos. Si la última queda sola, se centra y es más ancha.
      className="mueble mx-auto flex w-full max-w-3xl flex-col lg:last:odd:col-span-2"
    >
      <header className="relative z-1 flex flex-wrap items-baseline justify-between gap-x-3 rounded-t-lg border-b-3 border-madera-oscura bg-madera px-5 py-3 shadow-md">
        <h3 className="min-w-0 text-2xl font-extrabold tracking-tight break-words">
          {material}
        </h3>
        <p className="text-sm">
          {count}, {totalGrams(spools)}
        </p>
      </header>
      {/* flex-1: si el mueble de al lado es más alto, este añade baldas vacías. */}
      <ul className="baldas mx-2 flex-1 border-x-10 border-madera sm:border-x-14">
        {groupByColor(spools).map((group, index) => (
          <ShelfSpool
            key={group[0].color_key}
            spools={group}
            jobCount={jobCounts.get(group[0].color_key) ?? 0}
            isLow={lowColors.has(group[0].color_key)}
            index={index}
            onClick={() => onSelect(group[0])}
          />
        ))}
      </ul>
      <div className="mx-2 h-6 border-t-2 border-madera-oscura bg-madera" />
      <div className="mx-6 flex justify-between">
        <span className="h-3 w-10 rounded-b-sm bg-madera-oscura" />
        <span className="h-3 w-10 rounded-b-sm bg-madera-oscura" />
      </div>
    </section>
  );
}

type ShelfSpoolProps = {
  /** Bobinas del mismo color: ocupan un solo hueco. */
  spools: Spool[];
  jobCount: number;
  isLow: boolean;
  index: number;
  onClick: () => void;
};

// El zoom compensa el de la bobina: en el móvil los avisos se leen igual.
const badge =
  "absolute -top-1 [zoom:calc(0.85/var(--escala))] grid h-7 place-items-center rounded-full text-sm font-bold shadow-md ring-2 ring-trasera";

function ShelfSpool({
  spools,
  jobCount,
  isLow,
  index,
  onClick,
}: ShelfSpoolProps) {
  const [spool, next] = spools; // La que se ve delante y la que asoma detrás.
  const several = spools.length > 1;
  const reducedMotion = useReducedMotion();
  const tilt = useMotionValue(-28);
  const roll = useMotionValue(0);

  // Al pasar el ratón, la bobina rueda un poco y se gira hacia quien mira.
  function turn(towardsViewer: boolean) {
    if (reducedMotion) return;
    const spring = { type: "spring", stiffness: 140, damping: 14 } as const;
    animate(tilt, towardsViewer ? -8 : -28, spring);
    animate(roll, towardsViewer ? 60 : 0, spring);
  }

  return (
    <li className="relative hover:z-10 focus-within:z-10">
      <motion.button
        type="button"
        onClick={onClick}
        onHoverStart={() => turn(true)}
        onHoverEnd={() => turn(false)}
        aria-label={[
          `${spool.material} ${spool.color_name}`,
          several ? `${spools.length} bobinas` : spool.brand,
          `quedan ${totalGrams(spools)}`,
          formatJobs(jobCount),
          ...(isLow ? ["conviene reponer"] : []),
        ].join(", ")}
        className="group flex h-(--fila) w-full cursor-pointer flex-col items-center rounded-2xl pt-(--hueco-superior) -outline-offset-4 focus-visible:outline-3 focus-visible:outline-acento"
        // Entrada: caen sobre la balda, una detrás de otra.
        initial={{ opacity: 0, y: -40 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{
          type: "spring",
          stiffness: 240,
          damping: 17,
          delay: Math.min(index, 14) * 0.04,
        }}
      >
        {/* origin-bottom: crece hacia arriba, sin despegarse de la balda. */}
        <span className="relative block origin-bottom [zoom:var(--escala)] transition-transform duration-300 ease-[cubic-bezier(.3,1.7,.5,1)] group-hover:scale-130 group-active:scale-120">
          <span className="absolute inset-x-4 -bottom-0.5 h-2.5 rounded-[50%] bg-black/35 blur-xs" />
          {next && (
            <span className="absolute -top-1 left-2.5 brightness-90">
              <Spool3D
                size={124}
                color={next.color_hex}
                level={spoolLevel(next)}
                tilt={-28}
              />
            </span>
          )}
          <Spool3D
            size={124}
            color={spool.color_hex}
            level={spoolLevel(spool)}
            tilt={tilt}
            roll={roll}
          />
          {/* Avisos: se colocan más cerca que la bobina para que no los tape. */}
          {isLow && (
            <span
              title="Queda poco: conviene reponer"
              className={`${badge} left-0 w-7 bg-error text-panel`}
            >
              !
            </span>
          )}
          {several && (
            <span
              className={`${badge} -right-1 min-w-7 bg-destacado px-2 text-destacado-texto`}
            >
              ×{spools.length}
            </span>
          )}
        </span>

        {/* Etiqueta colgada del tablón. El material ya lo dice el mueble. */}
        <span className="mt-2 block max-w-[calc(100%-0.375rem)] min-w-[70%] rounded-md bg-etiqueta px-1.5 py-1 text-xs shadow-sm sm:px-2.5 sm:text-sm/5">
          <span className="block truncate font-semibold">
            {spool.color_name}
          </span>
          <span className="block tabular-nums">{totalGrams(spools)}</span>
          <span className="block text-texto-suave tabular-nums">
            {formatJobs(jobCount)}
          </span>
        </span>
      </motion.button>
    </li>
  );
}
