import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "MockHR Hiring Systems",
  description: "Internal AI-Assisted Candidate Evaluation and HR Decision Cockpit",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="bg-slate-50 text-slate-900 antialiased min-h-screen flex flex-col">
        <header className="border-b border-slate-200 bg-white sticky top-0 z-40 shadow-sm">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <Link href="/" className="flex items-center space-x-2">
                <span className="text-xl font-bold bg-gradient-to-r from-teal-600 to-emerald-600 bg-clip-text text-transparent">
                  MockHR
                </span>
                <span className="text-xs uppercase tracking-wider font-semibold px-2 py-0.5 rounded bg-teal-50 text-teal-700 border border-teal-200">
                  Internal Systems
                </span>
              </Link>
            </div>
            <nav className="flex items-center space-x-4 text-sm font-medium">
              <Link
                href="/interview/tok_c2041"
                className="text-slate-600 hover:text-teal-600 transition-colors"
              >
                Candidate Experience Demo
              </Link>
              <Link
                href="/hr"
                className="inline-flex items-center px-3.5 py-1.5 rounded-lg bg-teal-600 text-white hover:bg-teal-700 transition-colors shadow-sm font-medium"
              >
                HR Evaluation Cockpit
              </Link>
            </nav>
          </div>
        </header>

        <main className="flex-1">{children}</main>

        <footer className="border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-500">
          MockHR Internal Systems • Human in the Loop: System Suggests, HR Decides.
        </footer>
      </body>
    </html>
  );
}
