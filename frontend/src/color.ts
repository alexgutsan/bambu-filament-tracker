/**
 * Posición de un color al ordenar la estantería, como en un arcoíris: rojos,
 * amarillos, verdes, azules y morados. Al final, los grises, de claro a oscuro.
 */
export function colorOrder(hex: string): number {
  // "#ff8000" pasa a tres números entre 0 y 1: rojo, verde y azul.
  const [r, g, b] = [1, 3, 5].map(
    (start) => parseInt(hex.slice(start, start + 2), 16) / 255,
  );
  const max = Math.max(r, g, b);
  const range = max - Math.min(r, g, b);

  // Si los tres se parecen, es un gris: va después de todos los tonos (360).
  if (range < 0.12) return 1000 - max * 100;

  // Fórmula habitual del tono, en grados de 0 a 360.
  if (max === r) return (60 * ((g - b) / range) + 360) % 360;
  if (max === g) return 60 * ((b - r) / range) + 120;
  return 60 * ((r - g) / range) + 240;
}
