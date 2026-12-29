import { animate, motion, useMotionValue, useTransform } from "motion/react";
import { useEffect } from "react";
import { formatGrams } from "../format";

/** Gramos que cuentan hasta su nuevo valor cuando cambian. */
export function AnimatedGrams({ value }: { value: string }) {
  const target = Number(value);
  // Un MotionValue cambia muchas veces por segundo sin redibujar el componente.
  const current = useMotionValue(target);
  const text = useTransform(current, (v) => formatGrams(v.toFixed(2)));

  useEffect(() => {
    const animation = animate(current, target, {
      duration: 0.7,
      ease: "easeOut",
    });
    return () => animation.stop();
  }, [current, target]);

  return <motion.span className="tabular-nums">{text}</motion.span>;
}
