import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SPDR — Parlay System",
  description: "Personal soccer parlay decision-support dashboard",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col">
        {/* Glassmorphism Navigation */}
        <nav className="sticky top-0 z-50 backdrop-blur-lg bg-white/80 border-b border-gray-200/50 shadow-[0_8px_32px_rgba(0,0,0,0.1)]">
          <div className="max-w-[1200px] mx-auto px-8 py-4 flex items-center gap-8">
            {/* Logo with gradient */}
            <a href="/" className="font-bold text-2xl tracking-tight bg-gradient-to-r from-[#FF6B6B] via-[#4ECDC4] to-[#45B7D1] bg-clip-text text-transparent hover:opacity-80 transition-opacity">
              SPDR
            </a>

            {/* Nav Links */}
            <div className="flex items-center gap-6">
              <a
                href="/"
                className="text-sm font-medium text-[#333] hover:bg-gradient-to-r hover:from-[#FF6B6B] hover:to-[#4ECDC4] hover:bg-clip-text hover:text-transparent transition-all duration-200"
              >
                Match Week
              </a>
              <a
                href="/top-picks"
                className="text-sm font-medium text-[#333] hover:bg-gradient-to-r hover:from-[#FF6B6B] hover:to-[#4ECDC4] hover:bg-clip-text hover:text-transparent transition-all duration-200"
              >
                Top Picks
              </a>
              <a
                href="/bankroll"
                className="text-sm font-medium text-[#333] hover:bg-gradient-to-r hover:from-[#FF6B6B] hover:to-[#4ECDC4] hover:bg-clip-text hover:text-transparent transition-all duration-200"
              >
                Bankroll
              </a>
            </div>

            {/* Right section - can add user menu later */}
            <div className="ml-auto flex items-center gap-4">
              <span className="text-xs font-medium text-gray-500 px-3 py-1 rounded-full bg-gray-100">
                Beta
              </span>
            </div>
          </div>
        </nav>

        {/* Main Content */}
        <main className="flex-1 px-8 py-8">
          <div className="max-w-[1200px] mx-auto w-full">
            {children}
          </div>
        </main>

        {/* Footer */}
        <footer className="border-t border-gray-200 bg-white/50 backdrop-blur-sm">
          <div className="max-w-[1200px] mx-auto px-8 py-6">
            <p className="text-xs text-gray-500 text-center">
              SPDR is a personal decision-support tool. All predictions are estimates with error bars.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
