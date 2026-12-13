import type { Metadata } from "next";
import "@fontsource-variable/sofia-sans/wght.css";
import "./globals.css";

export const metadata: Metadata = {
  title: "MakineNabız",
  description: "Titreşim verisinden makine arızalarını erken fark eden izleme paneli",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="tr"><body>{children}</body></html>;
}
