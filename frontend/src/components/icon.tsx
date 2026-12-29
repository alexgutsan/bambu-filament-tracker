// Dibujos de 24 x 24 hechos con líneas. Usan el color del texto que los rodea.
const paths = {
  shelf: "M4 3v18M20 3v18M4 10h16M4 18h16M8 6v4M12 5v5M9 14v4M15 13v5",
  chart: "M4 20h16M7 16v-4M12 16V6M17 16v-7",
  jobs: "M12 3 4 7.5v9L12 21l8-4.5v-9L12 3ZM4 7.5l8 4.5 8-4.5M12 12v9",
  wrench:
    "M14.7 6.3a4 4 0 0 0-5.4 5.2L4 16.8 7.2 20l5.3-5.3a4 4 0 0 0 5.2-5.4l-2.5 2.5-2.7-.3-.3-2.7Z",
  layers: "m12 4 9 5-9 5-9-5 9-5ZM3 14l9 5 9-5",
  plus: "M12 5v14M5 12h14",
  download: "M12 4v12M7 11l5 5 5-5M5 20h14",
  check: "m5 12.5 4.5 4.5L19 7.5",
  cross: "M7 7l10 10M17 7 7 17",
  stop: "M6 12h12",
};

export type IconName = keyof typeof paths;

export function Icon({ name }: { name: IconName }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      className="size-5 shrink-0 fill-none stroke-current stroke-2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={paths[name]} />
    </svg>
  );
}
