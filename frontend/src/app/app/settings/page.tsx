"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  KeyRound,
  Trash2,
  AlertTriangle,
  Loader2,
  CheckCircle2,
  ShieldAlert,
  User,
  LogOut,
} from "lucide-react";
import * as Dialog from "@radix-ui/react-dialog";
import { api, ApiError } from "@/lib/api";
import { getPasswordReasonMessage, formatDate } from "@/lib/utils";
import { Frame, Kicker, TactileButton, tactileButtonClasses } from "@/components/ui";

const INPUT =
  "h-10 w-full rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] px-3 text-sm text-[var(--text-primary)] " +
  "focus:border-[var(--accent)] focus:outline-none focus:ring-1 focus:ring-[var(--accent)]";
const LABEL = "mb-1.5 block font-mono text-[10.5px] font-semibold uppercase tracking-[1.2px] text-[var(--text-muted)]";
const DIALOG =
  "fixed left-1/2 top-1/2 z-50 w-[calc(100%-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 rounded-xs border bg-[var(--bg-card)] " +
  "text-[var(--text-primary)] shadow-[0_16px_48px_rgba(12,10,9,0.18)] focus:outline-none";

function Notice({ tone, children }: { tone: "success" | "error"; children: React.ReactNode }) {
  const success = tone === "success";
  const Icon = success ? CheckCircle2 : AlertTriangle;
  return (
    <div
      role={success ? "status" : "alert"}
      className={
        success
          ? "flex items-center gap-2 rounded-xs border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/40 dark:text-emerald-300"
          : "flex items-center gap-2 rounded-xs border border-red-200 bg-red-50 p-3 text-sm text-red-800 dark:border-red-800/60 dark:bg-red-950/40 dark:text-red-300"
      }
    >
      <Icon className="size-4 shrink-0" aria-hidden="true" />
      <span>{children}</span>
    </div>
  );
}

export default function SettingsPage() {
  const router = useRouter();
  const queryClient = useQueryClient();

  const { data: user, isLoading: isUserLoading } = useQuery({
    queryKey: ["currentUser"],
    queryFn: () => api.getCurrentUser(),
  });

  // Change Password State
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [isChangingPassword, setIsChangingPassword] = useState(false);
  const [passwordSuccess, setPasswordSuccess] = useState<string | null>(null);
  const [passwordError, setPasswordError] = useState<string | null>(null);

  // Sign out other sessions
  const [isRevoking, setIsRevoking] = useState(false);
  const [revokeResult, setRevokeResult] = useState<{ tone: "success" | "error"; text: string } | null>(null);

  const handleRevokeOthers = async () => {
    setIsRevoking(true);
    setRevokeResult(null);
    try {
      const { revoked } = await api.revokeOtherSessions();
      setRevokeResult({
        tone: "success",
        text: revoked === 0 ? "No other devices were signed in." : `Signed out ${revoked} other ${revoked === 1 ? "device" : "devices"}.`,
      });
    } catch (err: unknown) {
      setRevokeResult({ tone: "error", text: err instanceof Error ? err.message : "Could not sign out other devices." });
    } finally {
      setIsRevoking(false);
    }
  };

  // Delete All Documents State
  const [isDeleteDocsOpen, setIsDeleteDocsOpen] = useState(false);
  const [isDeletingDocs, setIsDeletingDocs] = useState(false);
  const [deleteDocsSuccess, setDeleteDocsSuccess] = useState<string | null>(null);
  const [deleteDocsError, setDeleteDocsError] = useState<string | null>(null);

  // Delete Account State
  const [isDeleteAccountOpen, setIsDeleteAccountOpen] = useState(false);
  const [deleteAccountPassword, setDeleteAccountPassword] = useState("");
  const [isDeletingAccount, setIsDeletingAccount] = useState(false);
  const [deleteAccountError, setDeleteAccountError] = useState<string | null>(null);

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setPasswordError(null);
    setPasswordSuccess(null);

    if (!currentPassword) {
      setPasswordError("Current password is required.");
      return;
    }

    if (newPassword.length < 12) {
      setPasswordError("New password must be at least 12 characters.");
      return;
    }

    if (newPassword !== confirmPassword) {
      setPasswordError("New passwords do not match.");
      return;
    }

    setIsChangingPassword(true);

    try {
      await api.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setPasswordSuccess("Password updated successfully. All other active sessions have been revoked.");
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        if (err.error === "weak_password") {
          setPasswordError(getPasswordReasonMessage(err.reason) || err.detail);
        } else if (err.error === "invalid_credentials") {
          setPasswordError("Current password was incorrect.");
        } else {
          setPasswordError(err.detail || "Failed to update password.");
        }
      } else {
        const msg = err instanceof Error ? err.message : "Failed to update password.";
        setPasswordError(msg);
      }
    } finally {
      setIsChangingPassword(false);
    }
  };

  const handleDeleteAllDocuments = async () => {
    setIsDeletingDocs(true);
    setDeleteDocsError(null);
    setDeleteDocsSuccess(null);

    try {
      await api.deleteAllDocuments();
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      queryClient.invalidateQueries({ queryKey: ["comparisons"] });
      setDeleteDocsSuccess("All your contracts and analysis findings have been permanently deleted.");
      setIsDeleteDocsOpen(false);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to delete documents.";
      setDeleteDocsError(msg);
    } finally {
      setIsDeletingDocs(false);
    }
  };

  const handleDeleteAccount = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!deleteAccountPassword) {
      setDeleteAccountError("Please enter your account password to confirm deletion.");
      return;
    }

    setIsDeletingAccount(true);
    setDeleteAccountError(null);

    try {
      await api.deleteAccount(deleteAccountPassword);
      queryClient.clear();
      setIsDeleteAccountOpen(false);
      router.push("/");
    } catch (err: unknown) {
      if (err instanceof ApiError && err.error === "invalid_credentials") {
        setDeleteAccountError("Incorrect password. Account was not deleted.");
      } else {
        const msg = err instanceof Error ? err.message : "Failed to delete account.";
        setDeleteAccountError(msg);
      }
    } finally {
      setIsDeletingAccount(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-8 sm:px-6 sm:py-10">
      <Link
        href="/app"
        className="mb-6 inline-flex items-center gap-1.5 rounded-xs text-sm text-[var(--text-secondary)] transition-colors hover:text-[var(--text-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
      >
        <ArrowLeft className="size-3.5" aria-hidden="true" />
        Return to Workbench
      </Link>

      <div className="mb-8">
        <Kicker>Settings</Kicker>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[var(--text-primary)] sm:text-3xl">Account Settings</h1>
        <p className="mt-2 text-sm text-[var(--text-secondary)]">Your profile, password and stored contract data.</p>
      </div>

      <div className="space-y-6">
        <Frame
          aria-labelledby="profile-heading"
          kicker={
            <span id="profile-heading" className="inline-flex items-center gap-1.5">
              <User className="size-3.5" aria-hidden="true" />
              Profile Information
            </span>
          }
        >
          {isUserLoading ? (
            <p className="flex items-center gap-2 text-sm text-[var(--text-muted)]" role="status">
              <Loader2 className="size-4 animate-spin text-[var(--accent)]" aria-hidden="true" />
              Loading profile…
            </p>
          ) : user ? (
            <dl className="grid grid-cols-1 gap-5 sm:grid-cols-2">
              <div>
                <dt className={LABEL}>Full name</dt>
                <dd className="text-sm font-medium text-[var(--text-primary)]">{user.full_name || "—"}</dd>
              </div>
              <div>
                <dt className={LABEL}>Email address</dt>
                <dd className="break-all text-sm font-medium text-[var(--text-primary)]">{user.email}</dd>
              </div>
              <div>
                <dt className={LABEL}>Verification status</dt>
                <dd>
                  {user.email_verified ? (
                    <span className="inline-flex items-center gap-1 rounded-xs border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 font-mono text-[10.5px] uppercase tracking-wider text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/40 dark:text-emerald-300">
                      <CheckCircle2 className="size-3" aria-hidden="true" />
                      Verified
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-xs border border-amber-200 bg-amber-50 px-1.5 py-0.5 font-mono text-[10.5px] uppercase tracking-wider text-amber-800 dark:border-amber-800/60 dark:bg-amber-950/40 dark:text-amber-300">
                      <AlertTriangle className="size-3" aria-hidden="true" />
                      Unverified
                    </span>
                  )}
                </dd>
              </div>
              <div>
                <dt className={LABEL}>Member since</dt>
                <dd className="font-mono text-sm tabular-nums text-[var(--text-secondary)]">{formatDate(user.created_at)}</dd>
              </div>
            </dl>
          ) : null}
        </Frame>

        <Frame
          aria-labelledby="password-heading"
          kicker={
            <span id="password-heading" className="inline-flex items-center gap-1.5">
              <KeyRound className="size-3.5" aria-hidden="true" />
              Change Password
            </span>
          }
        >
          <form onSubmit={handleChangePassword} className="max-w-md space-y-4">
            {passwordSuccess && <Notice tone="success">{passwordSuccess}</Notice>}
            {passwordError && <Notice tone="error">{passwordError}</Notice>}
            <div>
              <label htmlFor="currentPassword" className={LABEL}>
                Current password
              </label>
              <input
                id="currentPassword"
                type="password"
                required
                autoComplete="current-password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className={INPUT}
              />
            </div>
            <div>
              <label htmlFor="newPassword" className={LABEL}>
                New password (12+ characters)
              </label>
              <input
                id="newPassword"
                type="password"
                required
                minLength={12}
                autoComplete="new-password"
                aria-describedby="newPasswordHint"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className={INPUT}
              />
              <p id="newPasswordHint" className="mt-1.5 text-xs text-[var(--text-muted)]">
                Must not match common passwords or contain your name/email.
              </p>
            </div>
            <div>
              <label htmlFor="confirmNewPassword" className={LABEL}>
                Confirm new password
              </label>
              <input
                id="confirmNewPassword"
                type="password"
                required
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className={INPUT}
              />
            </div>
            <TactileButton type="submit" size="sm" disabled={isChangingPassword}>
              {isChangingPassword && <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />}
              {isChangingPassword ? "Updating…" : "Update Password"}
            </TactileButton>
          </form>
        </Frame>

        <Frame
          aria-labelledby="sessions-heading"
          kicker={
            <span id="sessions-heading" className="inline-flex items-center gap-1.5">
              <LogOut className="size-3.5" aria-hidden="true" />
              Signed-in devices
            </span>
          }
        >
          <p className="mb-4 max-w-xl text-sm leading-relaxed text-[var(--text-secondary)]">
            Lost a device or signed in on a shared computer? Sign out everywhere except this browser.
          </p>
          {revokeResult && (
            <div className="mb-4">
              <Notice tone={revokeResult.tone}>{revokeResult.text}</Notice>
            </div>
          )}
          <TactileButton variant="secondary" size="sm" onClick={handleRevokeOthers} disabled={isRevoking}>
            {isRevoking && <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />}
            {isRevoking ? "Signing out…" : "Sign out other devices"}
          </TactileButton>
        </Frame>

        <Frame
          aria-labelledby="data-heading"
          kicker={
            <span id="data-heading" className="inline-flex items-center gap-1.5">
              <Trash2 className="size-3.5" aria-hidden="true" />
              Stored documents
            </span>
          }
        >
          <p className="mb-4 max-w-xl text-sm leading-relaxed text-[var(--text-secondary)]">
            Permanently delete every contract you uploaded, with its clauses, findings, comparisons and risk
            summaries. Your account stays open.
          </p>
          {deleteDocsSuccess && (
            <div className="mb-4">
              <Notice tone="success">{deleteDocsSuccess}</Notice>
            </div>
          )}

          <Dialog.Root
            open={isDeleteDocsOpen}
            onOpenChange={(open) => {
              if (isDeletingDocs) return;
              setIsDeleteDocsOpen(open);
              if (open) setDeleteDocsError(null);
            }}
          >
            <Dialog.Trigger asChild>
              <button type="button" className={tactileButtonClasses("secondary", "sm", "text-red-700 dark:text-red-400")}>
                Delete all my documents
              </button>
            </Dialog.Trigger>
            <Dialog.Portal>
              <Dialog.Overlay className="fixed inset-0 z-50 bg-stone-950/40 backdrop-blur-sm" />
              <Dialog.Content className={`${DIALOG} border-[var(--border-subtle)]`}>
                <div className="p-6">
                  <Dialog.Title className="flex items-center gap-2 text-base font-semibold">
                    <AlertTriangle className="size-4 text-amber-600 dark:text-amber-400" aria-hidden="true" />
                    Confirm Bulk Deletion
                  </Dialog.Title>
                  <Dialog.Description className="mt-2 text-sm leading-relaxed text-[var(--text-secondary)]">
                    Delete <strong className="text-[var(--text-primary)]">all uploaded contracts</strong>? This cannot be
                    undone. All extracted clauses, findings, comparisons and risk analyses will be erased.
                  </Dialog.Description>
                  {deleteDocsError && (
                    <div className="mt-4">
                      <Notice tone="error">{deleteDocsError}</Notice>
                    </div>
                  )}
                </div>
                <div className="flex items-center justify-end gap-2 border-t border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-6 py-3">
                  <Dialog.Close asChild>
                    <button type="button" disabled={isDeletingDocs} className={tactileButtonClasses("secondary", "sm")}>
                      Cancel
                    </button>
                  </Dialog.Close>
                  <button
                    type="button"
                    onClick={handleDeleteAllDocuments}
                    disabled={isDeletingDocs}
                    className={tactileButtonClasses("danger", "sm")}
                  >
                    {isDeletingDocs && <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />}
                    {isDeletingDocs ? "Deleting…" : "Confirm Delete All"}
                  </button>
                </div>
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>
        </Frame>

        <section
          aria-labelledby="danger-heading"
          className="relative rounded-xs border border-red-200 bg-red-50/50 dark:border-red-900/60 dark:bg-red-950/20"
        >
          <div className="flex min-h-11 items-center border-b border-red-200 px-6 py-2.5 dark:border-red-900/60">
            <h2
              id="danger-heading"
              className="flex items-center gap-1.5 font-mono text-[10.5px] font-semibold uppercase tracking-[1.4px] text-red-800 dark:text-red-400"
            >
              <ShieldAlert className="size-3.5" aria-hidden="true" />
              Danger Zone: Delete Account
            </h2>
          </div>
          <div className="p-6">
            <p className="mb-4 max-w-xl text-sm leading-relaxed text-[var(--text-secondary)]">
              Close your account, sign out every session, delete all documents and remove your personal data. This
              cannot be undone.
            </p>

            <Dialog.Root
              open={isDeleteAccountOpen}
              onOpenChange={(open) => {
                if (isDeletingAccount) return;
                setIsDeleteAccountOpen(open);
                if (!open) {
                  setDeleteAccountPassword("");
                  setDeleteAccountError(null);
                }
              }}
            >
              <Dialog.Trigger asChild>
                <button type="button" className={tactileButtonClasses("danger", "sm")}>
                  Delete Account
                </button>
              </Dialog.Trigger>
              <Dialog.Portal>
                <Dialog.Overlay className="fixed inset-0 z-50 bg-stone-950/50 backdrop-blur-sm" />
                <Dialog.Content className={`${DIALOG} border-red-300 dark:border-red-900`}>
                  <form onSubmit={handleDeleteAccount}>
                    <div className="p-6">
                      <Dialog.Title className="flex items-center gap-2 text-base font-semibold text-red-700 dark:text-red-400">
                        <ShieldAlert className="size-4" aria-hidden="true" />
                        Permanently Delete Account
                      </Dialog.Title>
                      <Dialog.Description className="mt-2 text-sm leading-relaxed text-[var(--text-secondary)]">
                        Enter your current password to confirm. All of your contracts and analysis will be deleted
                        immediately.
                      </Dialog.Description>

                      {deleteAccountError && (
                        <div className="mt-4">
                          <Notice tone="error">{deleteAccountError}</Notice>
                        </div>
                      )}

                      <div className="mt-4">
                        <label htmlFor="deleteAccountPassword" className={LABEL}>
                          Confirm your password
                        </label>
                        <input
                          id="deleteAccountPassword"
                          type="password"
                          autoComplete="current-password"
                          value={deleteAccountPassword}
                          onChange={(e) => setDeleteAccountPassword(e.target.value)}
                          className={`${INPUT} focus:border-red-600 focus:ring-red-600`}
                        />
                      </div>
                    </div>

                    <div className="flex items-center justify-end gap-2 border-t border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-6 py-3">
                      <Dialog.Close asChild>
                        <button type="button" disabled={isDeletingAccount} className={tactileButtonClasses("secondary", "sm")}>
                          Cancel
                        </button>
                      </Dialog.Close>
                      <button
                        type="submit"
                        disabled={Boolean(isDeletingAccount || !deleteAccountPassword)}
                        className={tactileButtonClasses("danger", "sm")}
                      >
                        {isDeletingAccount && <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />}
                        {isDeletingAccount ? "Deleting…" : "Permanently Delete"}
                      </button>
                    </div>
                  </form>
                </Dialog.Content>
              </Dialog.Portal>
            </Dialog.Root>
          </div>
        </section>
      </div>
    </div>
  );
}
