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
          <span className="font-bold text-lg tracking-tight text-white">
            Kraken<span className="text-blue-400"> OE</span>
          </span>
          <nav className="ml-8 flex gap-6 text-sm text-zinc-400">
            <a href="/pipeline" className="hover:text-white transition-colors">Pipeline</a>
            <a href="/outreach" className="hover:text-white transition-colors">Outreach</a>
            <a href="/settings" className="hover:text-white transition-colors">Settings</a>
          </nav>
        </header>
        <main className="p-6">{children}</main>
      </body>
    </html>
  );
}
