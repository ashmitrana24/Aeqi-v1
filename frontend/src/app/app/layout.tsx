import React from "react";
import { Header } from "@/components/header";

export default function AppLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen flex flex-col bg-[var(--bg-app)] text-[var(--text-primary)]">
      <Header />
      <main className="flex-1 flex flex-col">{children}</main>
      <footer className="border-t border-[var(--border-subtle)] bg-[var(--bg-card)] py-4 text-center text-xs text-[var(--text-muted)]">
        <div className="mx-auto max-w-7xl px-4">
          Aeqi flags items for human review. It is not legal advice.{" "}
          {/* The AGPL requires offering the source to everyone who uses the app over a network. */}
          <a
            href="https://github.com/ashmitrana24/Aeqi-v1"
            target="_blank"
            rel="noopener noreferrer"
            className="underline underline-offset-2 hover:text-[var(--text-primary)]"
          >
            Source code (AGPL-3.0)
          </a>
        </div>
      </footer>
    </div>
  );
}
