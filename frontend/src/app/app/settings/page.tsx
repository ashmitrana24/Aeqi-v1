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
} from "lucide-react";
import * as Dialog from "@radix-ui/react-dialog";
import { api, ApiError } from "@/lib/api";
import { getPasswordReasonMessage, formatDate } from "@/lib/utils";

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
      setDeleteDocsSuccess("All your contracts and analysis findings have been permanently deleted.");
      setIsDeleteDocsOpen(false);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to delete documents.";
      setDeleteDocsError(msg);
    } finally {
      setIsDeletingDocs(false);
    }
  };

  const handleDeleteAccount = async () => {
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
    <div className="mx-auto w-full max-w-4xl px-4 py-8 sm:px-6 sm:py-10 font-sans">
      <Link
        href="/app"
        className="inline-flex items-center gap-1.5 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)] mb-6 transition-colors"
      >
        <ArrowLeft className="size-3.5" />
        <span>Return to Workbench</span>
      </Link>

      <div className="mb-8">
        <h1 className="text-2xl font-semibold tracking-tight text-[var(--text-primary)]">
          Account Settings
        </h1>
        <p className="text-xs sm:text-sm text-[var(--text-secondary)] mt-1">
          Manage your credentials, security preferences, and contract data retention.
        </p>
      </div>

      <div className="space-y-8">
        {/* Profile Card */}
        <section aria-labelledby="profile-heading" className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-card)] p-5 sm:p-6 shadow-xs">
          <h2 id="profile-heading" className="text-sm font-semibold text-[var(--text-primary)] flex items-center gap-2 mb-4">
            <User className="size-4 text-[var(--accent)]" />
            <span>Profile Information</span>
          </h2>

          {isUserLoading ? (
            <div className="flex items-center gap-2 text-xs text-[var(--text-muted)] py-4">
              <Loader2 className="size-4 animate-spin text-[var(--accent)]" />
              <span>Loading user profile...</span>
            </div>
          ) : user ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div>
                <span className="text-[var(--text-muted)] block mb-0.5">Full name</span>
                <span className="font-medium text-[var(--text-primary)] text-sm">
                  {user.full_name || "—"}
                </span>
              </div>
              <div>
                <span className="text-[var(--text-muted)] block mb-0.5">Email address</span>
                <span className="font-medium text-[var(--text-primary)] text-sm">
                  {user.email}
                </span>
              </div>
              <div>
                <span className="text-[var(--text-muted)] block mb-0.5">Verification status</span>
                <span className="font-medium">
                  {user.email_verified ? (
                    <span className="text-emerald-600 dark:text-emerald-400 font-semibold">
                      Verified
                    </span>
                  ) : (
                    <span className="text-amber-600 dark:text-amber-400 font-semibold">
                      Unverified
                    </span>
                  )}
                </span>
              </div>
              <div>
                <span className="text-[var(--text-muted)] block mb-0.5">Member since</span>
                <span className="font-medium text-[var(--text-secondary)]">
                  {formatDate(user.created_at)}
                </span>
              </div>
            </div>
          ) : null}
        </section>

        {/* Change Password Card */}
        <section aria-labelledby="password-heading" className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-card)] p-5 sm:p-6 shadow-xs">
          <h2 id="password-heading" className="text-sm font-semibold text-[var(--text-primary)] flex items-center gap-2 mb-4">
            <KeyRound className="size-4 text-[var(--accent)]" />
            <span>Change Password</span>
          </h2>

          {passwordSuccess && (
            <div
              role="status"
              className="mb-4 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800 dark:border-emerald-900/50 dark:bg-emerald-950/40 dark:text-emerald-300"
            >
              <CheckCircle2 className="size-4 shrink-0 text-emerald-600" />
              <span>{passwordSuccess}</span>
            </div>
          )}

          {passwordError && (
            <div
              role="alert"
              className="mb-4 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700 dark:border-red-900/50 dark:bg-red-950/40 dark:text-red-300"
            >
              <AlertTriangle className="size-4 shrink-0 text-red-600" />
              <span>{passwordError}</span>
            </div>
          )}

          <form onSubmit={handleChangePassword} className="space-y-4 max-w-md">
            <div>
              <label
                htmlFor="currentPassword"
                className="block text-xs font-medium text-[var(--text-secondary)] mb-1"
              >
                Current password
              </label>
              <input
                id="currentPassword"
                type="password"
                required
                autoComplete="current-password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="h-10 w-full rounded-md border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-3 text-sm text-[var(--text-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--accent)]"
              />
            </div>

            <div>
              <label
                htmlFor="newPassword"
                className="block text-xs font-medium text-[var(--text-secondary)] mb-1"
              >
                New password (12+ characters)
              </label>
              <input
                id="newPassword"
                type="password"
                required
                autoComplete="new-password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="h-10 w-full rounded-md border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-3 text-sm text-[var(--text-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--accent)]"
              />
              <p className="mt-1 text-[11px] text-[var(--text-muted)] font-mono">
                Must not match common passwords or contain your name/email.
              </p>
            </div>

            <div>
              <label
                htmlFor="confirmNewPassword"
                className="block text-xs font-medium text-[var(--text-secondary)] mb-1"
              >
                Confirm new password
              </label>
              <input
                id="confirmNewPassword"
                type="password"
                required
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="h-10 w-full rounded-md border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-3 text-sm text-[var(--text-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--accent)]"
              />
            </div>

            <button
              type="submit"
              disabled={isChangingPassword}
              className="inline-flex h-9 items-center justify-center gap-2 rounded-md bg-[var(--accent)] px-4 text-xs font-medium text-[var(--accent-fg)] shadow-xs hover:opacity-90 transition-opacity disabled:opacity-50 cursor-pointer"
            >
              {isChangingPassword && <Loader2 className="size-3.5 animate-spin" />}
              <span>{isChangingPassword ? "Updating..." : "Update Password"}</span>
            </button>
          </form>
        </section>

        {/* Data & Privacy: Delete All Contracts */}
        <section aria-labelledby="data-heading" className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-card)] p-5 sm:p-6 shadow-xs">
          <h2 id="data-heading" className="text-sm font-semibold text-[var(--text-primary)] flex items-center gap-2 mb-2">
            <Trash2 className="size-4 text-amber-600" />
            <span>Purge Document Storage</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mb-4 max-w-xl leading-relaxed">
            Permanently delete all contracts, OCR extractions, and findings uploaded to your account.
            Files are safely unlinked and shared reference counts are released.
          </p>

          {deleteDocsSuccess && (
            <div
              role="status"
              className="mb-4 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800 dark:border-emerald-900/50 dark:bg-emerald-950/40 dark:text-emerald-300"
            >
              <CheckCircle2 className="size-4 shrink-0 text-emerald-600" />
              <span>{deleteDocsSuccess}</span>
            </div>
          )}

          {deleteDocsError && (
            <div
              role="alert"
              className="mb-4 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700 dark:border-red-900/50 dark:bg-red-950/40 dark:text-red-300"
            >
              <AlertTriangle className="size-4 shrink-0 text-red-600" />
              <span>{deleteDocsError}</span>
            </div>
          )}

          <Dialog.Root open={isDeleteDocsOpen} onOpenChange={setIsDeleteDocsOpen}>
            <Dialog.Trigger asChild>
              <button
                type="button"
                className="inline-flex h-9 items-center justify-center rounded-md border border-amber-300 bg-amber-50 px-4 text-xs font-medium text-amber-900 hover:bg-amber-100 transition-colors dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-200 cursor-pointer"
              >
                Delete all my documents
              </button>
            </Dialog.Trigger>
            <Dialog.Portal>
              <Dialog.Overlay className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs" />
              <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-full max-w-md -translate-x-1/2 -translate-y-1/2 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-card)] p-6 shadow-2xl text-[var(--text-primary)]">
                <Dialog.Title className="text-base font-semibold text-amber-600 flex items-center gap-2">
                  <AlertTriangle className="size-5" />
                  <span>Confirm Bulk Deletion</span>
                </Dialog.Title>
                <Dialog.Description className="mt-2 text-xs sm:text-sm text-[var(--text-secondary)] leading-relaxed">
                  Are you sure you want to delete <strong>all uploaded contracts</strong>?
                  This action cannot be undone. All extracted clauses, findings, and risk analyses will be erased.
                </Dialog.Description>
                <div className="mt-6 flex items-center justify-end gap-3">
                  <Dialog.Close asChild>
                    <button
                      type="button"
                      disabled={isDeletingDocs}
                      className="rounded-lg border border-[var(--border-subtle)] px-3 py-1.5 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-card-muted)]"
                    >
                      Cancel
                    </button>
                  </Dialog.Close>
                  <button
                    type="button"
                    onClick={handleDeleteAllDocuments}
                    disabled={isDeletingDocs}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 px-4 py-1.5 text-xs font-medium text-white hover:bg-amber-700 transition-colors disabled:opacity-50"
                  >
                    {isDeletingDocs && <Loader2 className="size-3.5 animate-spin" />}
                    <span>{isDeletingDocs ? "Deleting..." : "Confirm Delete All"}</span>
                  </button>
                </div>
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>
        </section>

        {/* Danger Zone: Delete Account */}
        <section aria-labelledby="danger-heading" className="rounded-xl border border-red-200 bg-red-50/40 p-5 sm:p-6 dark:border-red-950/60 dark:bg-red-950/20 shadow-xs">
          <h2 id="danger-heading" className="text-sm font-semibold text-red-700 dark:text-red-400 flex items-center gap-2 mb-2">
            <ShieldAlert className="size-4" />
            <span>Danger Zone: Delete Account</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mb-4 max-w-xl leading-relaxed">
            Permanently close your account, invalidate all sessions, cascade delete all documents,
            and purge all personal data. This cannot be undone.
          </p>

          <Dialog.Root open={isDeleteAccountOpen} onOpenChange={setIsDeleteAccountOpen}>
            <Dialog.Trigger asChild>
              <button
                type="button"
                className="inline-flex h-9 items-center justify-center rounded-md bg-red-600 px-4 text-xs font-medium text-white hover:bg-red-700 transition-colors cursor-pointer"
              >
                Delete Account
              </button>
            </Dialog.Trigger>
            <Dialog.Portal>
              <Dialog.Overlay className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs" />
              <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-full max-w-md -translate-x-1/2 -translate-y-1/2 rounded-xl border border-red-300 bg-[var(--bg-card)] p-6 shadow-2xl text-[var(--text-primary)]">
                <Dialog.Title className="text-base font-semibold text-red-600 flex items-center gap-2">
                  <ShieldAlert className="size-5" />
                  <span>Permanently Delete Account</span>
                </Dialog.Title>
                <Dialog.Description className="mt-2 text-xs sm:text-sm text-[var(--text-secondary)] leading-relaxed">
                  To confirm account deletion, please enter your current account password.
                  All associated contracts and analytical models will be immediately destroyed.
                </Dialog.Description>

                {deleteAccountError && (
                  <div
                    role="alert"
                    className="mt-3 flex items-center gap-2 rounded-md border border-red-200 bg-red-50 p-2.5 text-xs text-red-700 dark:border-red-900/50 dark:bg-red-950/40 dark:text-red-300"
                  >
                    <AlertTriangle className="size-4 shrink-0 text-red-600" />
                    <span>{deleteAccountError}</span>
                  </div>
                )}

                <div className="mt-4">
                  <label
                    htmlFor="deleteAccountPassword"
                    className="block text-xs font-medium text-[var(--text-secondary)] mb-1"
                  >
                    Confirm your password
                  </label>
                  <input
                    id="deleteAccountPassword"
                    type="password"
                    value={deleteAccountPassword}
                    onChange={(e) => setDeleteAccountPassword(e.target.value)}
                    placeholder="••••••••••••"
                    className="h-10 w-full rounded-md border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-3 text-sm text-[var(--text-primary)] focus:outline-none focus:ring-1 focus:ring-red-500"
                  />
                </div>

                <div className="mt-6 flex items-center justify-end gap-3">
                  <Dialog.Close asChild>
                    <button
                      type="button"
                      disabled={isDeletingAccount}
                      className="rounded-lg border border-[var(--border-subtle)] px-3 py-1.5 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-card-muted)]"
                    >
                      Cancel
                    </button>
                  </Dialog.Close>
                  <button
                    type="button"
                    onClick={handleDeleteAccount}
                    disabled={Boolean(isDeletingAccount || !deleteAccountPassword)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-red-600 px-4 py-1.5 text-xs font-medium text-white hover:bg-red-700 transition-colors disabled:opacity-50"
                  >
                    {isDeletingAccount && <Loader2 className="size-3.5 animate-spin" />}
                    <span>{isDeletingAccount ? "Deleting..." : "Permanently Delete"}</span>
                  </button>
                </div>
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>
        </section>
      </div>
    </div>
  );
}
