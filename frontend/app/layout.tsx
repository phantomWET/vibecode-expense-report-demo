import type { ReactNode } from "react";
import "@fontsource-variable/golos-text";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "./style.css";
export const metadata = { title: "Отчёт по расходам" };
export default function Layout({children}: {children: ReactNode}) {
  return <html lang="ru"><body>{children}</body></html>;
}
