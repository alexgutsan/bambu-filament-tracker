import { AnimatePresence, motion } from "motion/react";
import { useState, type ReactNode } from "react";
import { formatGrams, formatPrice } from "../format";
import { cardStyle } from "../styles";
import { ColorDot } from "./color-dot";
import { Icon, type IconName } from "./icon";

type ExpandableRowProps = {
  icon: IconName;
  iconStyle: string;
  title: string;
  /** Texto pequeño bajo el título. */
  info: ReactNode;
  colors: (string | null)[];
  grams: string;
  cost: string | null;
  status: { text: string; style: string };
  /** Lo que se ve al desplegarla. */
  children: ReactNode;
};

/** Fila de la lista de trabajos: un trabajo o un grupo. Se despliega al pulsarla. */
export function ExpandableRow({
  icon,
  iconStyle,
  title,
  info,
  colors,
  grams,
  cost,
  status,
  children,
}: ExpandableRowProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <article className={`${cardStyle} min-w-0 overflow-hidden`}>
      <button
        onClick={() => setExpanded(!expanded)}
        aria-expanded={expanded}
        className="grid w-full cursor-pointer grid-cols-[2.75rem_1fr] items-center gap-x-4 gap-y-3 px-5 py-4 text-left transition-colors hover:bg-fondo/60 md:grid-cols-[2.75rem_1fr_8rem_6rem_9rem] md:gap-x-6 md:px-6"
      >
        <span
          className={`grid size-11 place-items-center rounded-2xl ${iconStyle}`}
        >
          <Icon name={icon} />
        </span>
        <span className="min-w-0">
          <span className="block text-lg font-semibold break-words">
            {title}
          </span>
          <span className="block text-sm text-texto-suave">{info}</span>
        </span>
        {/* En pantallas estrechas van en una línea; en las anchas, "contents"
            hace que cada dato ocupe su propia columna. */}
        <span className="col-start-2 flex flex-wrap items-center gap-3 md:contents">
          <span className="flex flex-wrap gap-1 md:justify-end">
            {colors.map((color, index) => (
              <ColorDot key={index} color={color} />
            ))}
          </span>
          <span className="font-semibold tabular-nums md:text-right">
            {formatGrams(grams)}
            {cost !== null && (
              <span className="block text-sm font-normal text-texto-suave">
                ≈ {formatPrice(cost)}
              </span>
            )}
          </span>
          <span
            className={`rounded-full px-3 py-1 text-sm font-medium md:justify-self-end ${status.style}`}
          >
            {status.text}
          </span>
        </span>
      </button>

      <AnimatePresence initial={false}>
        {expanded && (
          <motion.div
            className="overflow-hidden"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25, ease: "easeOut" }}
          >
            {children}
          </motion.div>
        )}
      </AnimatePresence>
    </article>
  );
}
