import { MotionConfig, motion } from "motion/react";

// Radios del dibujo, en unidades del SVG (el lienzo mide 200 x 200).
const HUB_RADIUS = 34;
const FULL_RADIUS = 86;

type SpoolGraphicProps = {
  /** Color CSS del filamento. */
  color: string;
  /** Filamento restante: de 0 (vacía) a 1 (llena). */
  level: number;
};

/** Bobina vista de frente: cuanto menos filamento queda, más fino es el anillo. */
export function SpoolGraphic({ color, level }: SpoolGraphicProps) {
  // Tras una corrección puede quedar más que al principio: limitamos a 0-1.
  const visibleLevel = Math.min(Math.max(level, 0), 1);
  const filamentRadius = HUB_RADIUS + (FULL_RADIUS - HUB_RADIUS) * visibleLevel;

  return (
    // reducedMotion="user" respeta a quien desactiva animaciones en su sistema.
    <MotionConfig reducedMotion="user">
      <motion.svg
        viewBox="0 0 200 200"
        aria-hidden="true" // Es decorativo: los lectores de pantalla lo ignoran.
        className="mx-auto w-full max-w-72"
        initial={{ rotate: -120 }}
        animate={{ rotate: 0 }}
        transition={{ duration: 1.4, ease: "easeOut" }}
      >
        {/* Tapa de la bobina. */}
        <circle cx="100" cy="100" r="96" className="fill-borde" />

        {/* Filamento: se dibuja lleno y baja hasta su nivel real. */}
        <motion.circle
          cx="100"
          cy="100"
          fill={color}
          // Borde fino para distinguir los colores parecidos al fondo.
          stroke="currentColor"
          strokeOpacity={0.25}
          initial={{ r: FULL_RADIUS }}
          animate={{ r: filamentRadius }}
          transition={{ duration: 1.4, ease: "easeOut" }}
        />

        {/* Centro gris, para que no se confunda con filamento blanco ni negro.
            Sus tres huecos hacen visible el giro. */}
        <circle cx="100" cy="100" r={HUB_RADIUS} className="fill-texto-suave" />
        {[0, 120, 240].map((angle) => (
          <circle
            key={angle}
            cx="100"
            cy="80"
            r="6"
            className="fill-borde"
            transform={`rotate(${angle} 100 100)`}
          />
        ))}
        <circle cx="100" cy="100" r="9" className="fill-fondo" />
      </motion.svg>
    </MotionConfig>
  );
}
