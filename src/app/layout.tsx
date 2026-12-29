import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

// Título y descripción que muestra la pestaña del navegador.
export const metadata: Metadata = {
  title: "Bambu Tracker",
  description: "Inventario y consumo de filamento para tu Bambu Lab",
};

// Estructura común a todas las páginas. `children` es la página actual.
export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es">
      <body className="min-h-screen font-sans antialiased">{children}</body>
    </html>
  );
}
