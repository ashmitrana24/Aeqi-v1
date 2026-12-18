"use client";

import React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Sun, Moon, LogOut, Settings as SettingsIcon, CheckCircle2, AlertTriangle } from "lucide-react";
import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTheme } from "./theme-provider";
import { api } from "@/lib/api";
import { AeqiLogo } from "@/components/landing/Icons";

export function Header() {
  const { theme, toggleTheme } = useTheme();
  const router = useRouter();
  const queryClient = useQueryClient();

  const { data: user } = useQuery({
    queryKey: ["currentUser"],
    queryFn: () => api.getCurrentUser(),
    retry: false,
  });

  const handleLogout = async () => {
    try {
      await api.logout();
    } catch {
      // Proceed even if network fails
    } finally {
      queryClient.clear();
      router.push("/login");
    }
  };

  return (
    <header className="sticky top-0 z-30 w-full border-b border-[var(--border-subtle)] bg-[var(--bg-card)]/80 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-6">
          <Link
            href="/app"
            className="flex items-center gap-3 text-[var(--text-primary)] hover:opacity-80 transition-opacity rounded-xs focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[var(--accent)]"
          >
            <AeqiLogo logoClassName="h-6 w-auto" className="text-[var(--text-primary)]" title="Aeqi workbench home" />
            <span className="hidden sm:inline font-mono text-[10.5px] font-semibold uppercase tracking-[1.4px] text-[var(--text-muted)] border-l border-[var(--border-subtle)] pl-3">
              Workbench
            </span>
          </Link>
          <nav className="hidden sm:flex items-center gap-4 text-xs font-medium">
            <Link
              href="/app"
              className="text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors"
            >
              Documents
            </Link>
            <Link
              href="/app/compare"
              className="text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors"
            >
              Compare
            </Link>
          </nav>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            className="flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-card)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-card-muted)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)] cursor-pointer"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          {user ? (
            <DropdownMenu.Root>
              <DropdownMenu.Trigger asChild>
                <button
                  aria-label="User account menu"
                  className="flex items-center gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-card)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--bg-card-muted)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)] cursor-pointer"
                >
                  <div className="flex size-6 items-center justify-center rounded-full bg-[var(--accent-subtle)] text-[var(--accent)] font-semibold text-[11px]">
                    {user.full_name ? user.full_name.charAt(0).toUpperCase() : user.email.charAt(0).toUpperCase()}
                  </div>
                  <span className="max-w-[120px] truncate hidden sm:inline">
                    {user.full_name || user.email}
                  </span>
                </button>
              </DropdownMenu.Trigger>

              <DropdownMenu.Portal>
                <DropdownMenu.Content
                  align="end"
                  className="z-50 min-w-[220px] rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-card)] p-1.5 shadow-xl text-xs text-[var(--text-primary)] animate-in fade-in-50 zoom-in-95"
                >
                  <div className="px-2.5 py-2 border-b border-[var(--border-subtle)] mb-1">
                    <p className="font-semibold text-sm truncate">{user.full_name || "Account"}</p>
                    <p className="text-[11px] text-[var(--text-muted)] truncate mt-0.5">{user.email}</p>
                    <div className="mt-2 flex items-center gap-1.5">
                      {user.email_verified ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-medium text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300">
                          <CheckCircle2 className="size-3" />
                          Verified
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-medium text-amber-700 dark:bg-amber-950/40 dark:text-amber-300">
                          <AlertTriangle className="size-3" />
                          Unverified
                        </span>
                      )}
                    </div>
                  </div>

                  <DropdownMenu.Item
                    onClick={() => router.push("/app/settings")}
                    className="flex cursor-pointer items-center gap-2 rounded-md px-2.5 py-2 text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-card-muted)] focus:outline-none"
                  >
                    <SettingsIcon className="size-3.5" />
                    <span>Settings</span>
                  </DropdownMenu.Item>

                  <DropdownMenu.Separator className="my-1 h-px bg-[var(--border-subtle)]" />

                  <DropdownMenu.Item
                    onClick={handleLogout}
                    className="flex cursor-pointer items-center gap-2 rounded-md px-2.5 py-2 text-red-600 hover:bg-red-50 dark:hover:bg-red-950/40 focus:outline-none"
                  >
                    <LogOut className="size-3.5" />
                    <span>Log out</span>
                  </DropdownMenu.Item>
                </DropdownMenu.Content>
              </DropdownMenu.Portal>
            </DropdownMenu.Root>
          ) : (
            <Link
              href="/login"
              className="flex h-9 items-center justify-center rounded-lg bg-[var(--accent)] px-3 text-xs font-medium text-[var(--accent-fg)] hover:opacity-90 transition-opacity"
            >
              Sign in
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
