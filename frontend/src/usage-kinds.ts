/** Un gasto separado por motivo, en gramos. */
export type Breakdown = {
  print_grams: string;
  purge_grams: string;
  waste_grams: string;
};

// Cada tipo de gasto tiene siempre el mismo color, en toda la aplicación.
export const usageKinds = [
  { key: "print_grams", label: "Impresión", color: "bg-impresion" },
  { key: "purge_grams", label: "Purga", color: "bg-purga" },
  { key: "waste_grams", label: "Desecho", color: "bg-desecho" },
] as const;
