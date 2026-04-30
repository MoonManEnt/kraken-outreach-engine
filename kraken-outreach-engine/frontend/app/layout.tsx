import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Kraken Outreach Engine",
  description: "VPG AI Consultancy — Internal Sales Platform",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.className} bg-zinc-950 text-zinc-100 min-h-screen`}>
        <header className="border-b border-zinc-800 px-6 py-3 flex items-center gap-3">
          <span className="font-bold text-lg tracking-tight text-white">Kraken Outreach Engine</span>
          <span className="text-xs text-zinc-500 mt-0.5">VPG AI Consultancy</span>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
