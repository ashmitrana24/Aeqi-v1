"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Sun, Moon, LogOut, Settings as SettingsIcon, CheckCircle2, AlertTriangle, ShieldCheck, MessageSquare } from "lucide-react";
import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTheme } from "./theme-provider";
import { api } from "@/lib/api";
import { AeqiLogo } from "@/components/landing/Icons";
import { cn } from "@/lib/utils";
import { tactileButtonClasses } from "@/components/ui";
import { FeedbackDialog } from "@/components/feedback-dialog";

const NAV = [
  { href: "/app", label: "Documents", match: (p: string) => p === "/app" || p.startsWith("/app/documents") },
  { href: "/app/compare", label: "Compare", match: (p: string) => p.startsWith("/app/compare") },
];

const FOCUS_RING =
  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]";

const MENU_ITEM =
  "flex cursor-pointer items-center gap-2 rounded-xs px-2.5 py-2 outline-none select-none data-[highlighted]:bg-[var(--bg-card-muted)]";

export function Header() {
  const { theme, toggleTheme } = useTheme();
  const router = useRouter();
  const pathname = usePathname() ?? "";
  const queryClient = useQueryClient();
  const [feedbackOpen, setFeedbackOpen] = useState(false);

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
    <header className="sticky top-0 z-30 w-full border-b border-[var(--border-subtle)] bg-[var(--bg-app)]/85 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between gap-3 px-4 sm:px-6">
        <div className="flex min-w-0 items-center gap-4 sm:gap-6">
          <Link
            href="/app"
            className={cn("flex shrink-0 items-center gap-3 rounded-xs text-[var(--text-primary)] transition-opacity hover:opacity-80", FOCUS_RING)}
          >
            <AeqiLogo logoClassName="h-6 w-auto" className="text-[var(--text-primary)]" title="Aeqi workbench home" />
            <span className="hidden border-l border-[var(--border-subtle)] pl-3 font-mono text-[10.5px] font-semibold uppercase tracking-[1.4px] text-[var(--text-muted)] md:inline">
              Workbench
            </span>
          </Link>
          <nav aria-label="Main" className="flex items-center gap-1">
            {NAV.map((item) => {
              const active = item.match(pathname);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  className={cn(
                    "relative rounded-xs px-2 py-1.5 font-mono text-[11px] uppercase tracking-[0.84px] transition-colors sm:px-2.5",
                    active
                      ? "text-[var(--text-primary)] after:absolute after:inset-x-2 after:-bottom-[11px] after:h-0.5 after:bg-[var(--accent)]"
                      : "text-[var(--text-muted)] hover:text-[var(--text-primary)]",
                    FOCUS_RING,
                  )}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          {user?.email_verified && (
            <>
              {/* Phones have no room in the bar: the account menu offers feedback there. */}
              <button
                type="button"
                aria-label="Send feedback"
                onClick={() => setFeedbackOpen(true)}
                className={cn(
                  "hidden h-9 cursor-pointer items-center gap-2 rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] px-2.5 text-[var(--text-secondary)] transition-colors hover:border-[var(--border-hover)] hover:text-[var(--text-primary)] sm:flex",
                  FOCUS_RING,
                )}
              >
                <MessageSquare className="size-4" aria-hidden="true" />
                <span className="hidden font-mono text-[11px] uppercase tracking-[0.84px] lg:inline">Feedback</span>
              </button>
              <FeedbackDialog open={feedbackOpen} onOpenChange={setFeedbackOpen} />
            </>
          )}
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            className={cn(
              "flex size-9 cursor-pointer items-center justify-center rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] text-[var(--text-secondary)] transition-colors hover:border-[var(--border-hover)] hover:text-[var(--text-primary)]",
              FOCUS_RING,
            )}
          >
            {theme === "dark" ? <Sun className="size-4" /> : <Moon className="size-4" />}
          </button>

          {user ? (
            <DropdownMenu.Root>
              <DropdownMenu.Trigger asChild>
                <button
                  type="button"
                  aria-label="User account menu"
                  className={cn(
                    "flex h-9 cursor-pointer items-center gap-2 rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] pl-1.5 pr-1.5 text-xs font-medium text-[var(--text-primary)] transition-colors hover:border-[var(--border-hover)] sm:pr-2.5",
                    FOCUS_RING,
                  )}
                >
                  <span
                    aria-hidden="true"
                    className="flex size-6 items-center justify-center rounded-xs bg-stone-900 font-mono text-[11px] font-medium text-stone-50 dark:bg-stone-100 dark:text-stone-900"
                  >
                    {(user.full_name || user.email).charAt(0).toUpperCase()}
                  </span>
                  <span className="hidden max-w-[140px] truncate sm:inline">{user.full_name || user.email}</span>
                </button>
              </DropdownMenu.Trigger>

              <DropdownMenu.Portal>
                <DropdownMenu.Content
                  align="end"
                  sideOffset={6}
                  className="z-50 min-w-[232px] rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-1.5 text-xs text-[var(--text-primary)] shadow-[0_8px_24px_rgba(12,10,9,0.12)]"
                >
                  <div className="mb-1 border-b border-[var(--border-subtle)] px-2.5 pb-2.5 pt-2">
                    <p className="font-mono text-[10px] font-semibold uppercase tracking-[1.4px] text-[var(--text-muted)]">Signed in as</p>
                    <p className="mt-1 truncate text-sm font-semibold">{user.full_name || "Account"}</p>
                    <p className="mt-0.5 truncate text-[11px] text-[var(--text-secondary)]">{user.email}</p>
                    <div className="mt-2">
                      {user.email_verified ? (
                        <span className="inline-flex items-center gap-1 rounded-xs border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/40 dark:text-emerald-300">
                          <CheckCircle2 className="size-3" aria-hidden="true" />
                          Verified
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-xs border border-amber-200 bg-amber-50 px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-amber-800 dark:border-amber-800/60 dark:bg-amber-950/40 dark:text-amber-300">
                          <AlertTriangle className="size-3" aria-hidden="true" />
                          Unverified
                        </span>
                      )}
                    </div>
                  </div>

                  {user.email_verified && (
                    <DropdownMenu.Item
                      onSelect={() => setFeedbackOpen(true)}
                      className={cn(MENU_ITEM, "text-[var(--text-secondary)] data-[highlighted]:text-[var(--text-primary)] sm:hidden")}
                    >
                      <MessageSquare className="size-3.5" aria-hidden="true" />
                      <span>Send feedback</span>
                    </DropdownMenu.Item>
                  )}
                  {user.is_admin && (
                    <DropdownMenu.Item
                      onSelect={() => router.push("/app/admin")}
                      className={cn(MENU_ITEM, "text-[var(--text-secondary)] data-[highlighted]:text-[var(--text-primary)]")}
                    >
                      <ShieldCheck className="size-3.5" aria-hidden="true" />
                      <span>Admin</span>
                    </DropdownMenu.Item>
                  )}
                  <DropdownMenu.Item
                    onSelect={() => router.push("/app/settings")}
                    className={cn(MENU_ITEM, "text-[var(--text-secondary)] data-[highlighted]:text-[var(--text-primary)]")}
                  >
                    <SettingsIcon className="size-3.5" aria-hidden="true" />
                    <span>Settings</span>
                  </DropdownMenu.Item>

                  <DropdownMenu.Separator className="my-1 h-px bg-[var(--border-subtle)]" />

                  <DropdownMenu.Item
                    onSelect={handleLogout}
                    className={cn(MENU_ITEM, "text-red-700 data-[highlighted]:bg-red-50 dark:text-red-400 dark:data-[highlighted]:bg-red-950/40")}
                  >
                    <LogOut className="size-3.5" aria-hidden="true" />
                    <span>Log out</span>
                  </DropdownMenu.Item>
                </DropdownMenu.Content>
              </DropdownMenu.Portal>
            </DropdownMenu.Root>
          ) : (
            <Link href="/login" className={tactileButtonClasses("primary", "sm")}>
              Sign in
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
