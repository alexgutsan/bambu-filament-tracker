import { motion, type MotionValue } from "motion/react";

// Medidas, en porcentaje del radio de la bobina.
const HUB = 34; // Centro
const FULL = 90; // Filamento cuando está llena

type Spool3DProps = {
  /** Diámetro en píxeles. */
  size: number;
  /** Color CSS del filamento. */
  color: string;
  /** Filamento restante: de 0 (vacía) a 1 (llena). */
  level: number;
  /** Giro hacia los lados, en grados. */
  tilt?: MotionValue<number> | number;
  /** Giro como una rueda, en grados. */
  roll?: MotionValue<number> | number;
};

/**
 * Bobina en 3D hecha con CSS. Un círculo no tiene grosor: el volumen se
 * consigue apilando varios, cada uno más cerca del que mira (translateZ).
 */
export function Spool3D({
  size,
  color,
  level,
  tilt = -26,
  roll = 0,
}: Spool3DProps) {
  // Tras una corrección puede quedar más que al principio: limitamos a 0-1.
  const visibleLevel = Math.min(Math.max(level, 0), 1);
  const radius = HUB + (FULL - HUB) * visibleLevel;
  const thickness = size * 0.22;
  // Las pequeñas usan menos capas: no se nota y la página va más ligera.
  const isLarge = size > 150;
  const windings = isLarge ? 11 : 6;
  const flangeLayers = isLarge ? [-2, 0, 2] : [0];

  return (
    <div
      aria-hidden="true"
      style={{ width: size, height: size, perspective: size * 3 }}
    >
      <motion.div
        className="relative size-full transform-3d"
        style={{ rotateY: tilt, rotateX: 6 }}
      >
        <motion.div
          className="absolute inset-0 transform-3d"
          style={{ rotateZ: roll }}
        >
          <Flange z={-thickness / 2 - 2} layers={flangeLayers} />

          {/* Vueltas de filamento: alternan dos tonos para que se distingan. */}
          {Array.from({ length: windings }, (_, i) => (
            <div
              key={i}
              className="absolute rounded-full transition-[inset] duration-1000 ease-out"
              style={{
                inset: `${(100 - radius) / 2}%`,
                transform: `translateZ(${(i / (windings - 1) - 0.5) * thickness}px)`,
                background:
                  i === windings - 1
                    ? // La cara delantera muestra las vueltas como círculos.
                      `repeating-radial-gradient(circle, ${color} 0 3px, color-mix(in oklab, ${color}, black 14%) 3px 5px)`
                    : `color-mix(in oklab, ${color}, ${i % 2 ? "black 22%" : "white 8%"})`,
              }}
            />
          ))}

          <Flange z={thickness / 2 + 2} layers={flangeLayers} />
        </motion.div>

        {/* Brillo: no rueda con la bobina, porque la luz no se mueve. */}
        <div
          className="absolute inset-0 rounded-full bg-linear-135 from-white/35 via-transparent via-45% to-black/20"
          style={{ transform: `translateZ(${thickness / 2 + 6}px)` }}
        />
      </motion.div>
    </div>
  );
}

/** Tapa del carrete: un aro con radios que dejan ver el filamento. */
function Flange({ z, layers }: { z: number; layers: number[] }) {
  return layers.map((offset, i) => (
    <svg
      key={offset}
      viewBox="0 0 200 200"
      // Solo la capa delantera lleva el color de la cara; el resto son canto.
      className={`absolute inset-0 size-full ${i === layers.length - 1 ? "text-carrete" : "text-carrete-borde"}`}
      style={{ transform: `translateZ(${z + offset}px)` }}
    >
      {/* Hueco del centro. */}
      <circle cx="100" cy="100" r="17" className="fill-hueco" />
      <g fill="none" stroke="currentColor">
        <circle cx="100" cy="100" r="94" strokeWidth="11" />
        {[0, 60, 120, 180, 240, 300].map((angle) => (
          <path
            key={angle}
            d="M100 72V10"
            strokeWidth="7"
            transform={`rotate(${angle} 100 100)`}
          />
        ))}
        <circle cx="100" cy="100" r="25" strokeWidth="18" />
      </g>
      {/* Contorno fino, para separar el carrete del fondo. */}
      <circle
        cx="100"
        cy="100"
        r="99"
        fill="none"
        className="stroke-carrete-borde"
        strokeWidth="1.5"
      />
    </svg>
  ));
}
