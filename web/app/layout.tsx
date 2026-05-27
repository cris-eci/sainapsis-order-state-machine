  import type { Metadata } from "next";
  import { GeistSans } from "geist/font/sans";
  import { GeistMono } from "geist/font/mono";
  import { Toaster } from "sonner";
  import Link from "next/link";
  import "./globals.css";

  export const metadata: Metadata = {
    title: "Orders · Sainapsis",
    description: "Order state machine management interface",
  };

  export default function RootLayout({
    children,
  }: {
    children: React.ReactNode;
  }) {
    return (
      <html lang="en" className={`${GeistSans.variable} ${GeistMono.variable}`} suppressHydrationWarning>
        <body className="min-h-screen font-sans">
          <header className="sticky top-0 z-40 border-b border-border bg-bg/80 backdrop-blur">
            <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3 sm:px-6">
              <Link href="/" className="flex items-center gap-2 text-sm font-semibold tracking-tight">
                <span className="inline-block size-2 rounded-full bg-accent animate-pulse-subtle" />
                Sainapsis Orders
              </Link>
              <nav className="flex items-center gap-1">
                <Link href="/" className="rounded-md px-3 py-1.5 text-sm text-fg-muted transition hover:bg-bg-subtle hover:text-fg">
                  Orders
                </Link>
                <Link
                  href="/orders/new"
                  className="rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-accent-fg shadow-sm transition hover:bg-accent-hover focus-visible:ring-2 focus-visible:ring-accent 
  focus-visible:ring-offset-2 focus-visible:ring-offset-bg"
                >
                  New order
                </Link>
              </nav>
            </div>
          </header>
          <main className="mx-auto max-w-5xl px-4 py-6 sm:px-6 sm:py-10 animate-fade-in">
            {children}
          </main>
          <Toaster
            theme="system"
            position="bottom-right"
            toastOptions={{
              classNames: {
                toast: "!bg-bg-subtle !border-border !text-fg",
                description: "!text-fg-muted",
              },
            }}
          />
        </body>
      </html>
    );
  }