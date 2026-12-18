"use client";

import React from "react";
import { Scale, Clock, RefreshCw, Shield, DollarSign, ArrowRight, Calendar } from "lucide-react";
import { Kicker } from "@/components/ui";
import { cn } from "@/lib/utils";
import type { DocumentAttributesResponse, ClauseResponse } from "@/lib/api";

interface KeyTermsTabProps {
  attributes: DocumentAttributesResponse | null | undefined;
  clauses: ClauseResponse[];
  onSelectPage: (page: number) => void;
}

export function KeyTermsTab({ attributes, clauses, onSelectPage }: KeyTermsTabProps) {
  // Find clause associated with a label
  const findClauseForLabel = (labelPattern: string) => {
    return clauses.find((c) =>
      c.labels?.some((l) => l.label.toLowerCase().includes(labelPattern.toLowerCase()))
    );
  };

  const govLawClause = findClauseForLabel("governing_law");
  const termNoticeClause = findClauseForLabel("termination");
  const renewalClause = findClauseForLabel("renewal");
  const liabilityClause = findClauseForLabel("liability");
  const nonCompeteClause = findClauseForLabel("non_compete");
  const paymentClause = findClauseForLabel("payment");

  const terms = [
    {
      title: "Governing Law",
      icon: <Scale className="size-3.5" aria-hidden="true" />,
      value: attributes?.governing_law_jurisdiction || "Not found",
      clause: govLawClause,
    },
    {
      title: "Termination Notice",
      icon: <Clock className="size-3.5" aria-hidden="true" />,
      value:
        attributes?.termination_notice_days !== null && attributes?.termination_notice_days !== undefined
          ? `${attributes.termination_notice_days} days`
          : "Not found",
      clause: termNoticeClause,
    },
    {
      title: "Auto-renews",
      icon: <RefreshCw className="size-3.5" aria-hidden="true" />,
      value:
        attributes?.auto_renews === true
          ? "Yes (Automatic)"
          : attributes?.auto_renews === false
          ? "No (Fixed term)"
          : "Not found",
      clause: renewalClause,
    },
    {
      title: "Renewal Term",
      icon: <Calendar className="size-3.5" aria-hidden="true" />,
      value:
        attributes?.renewal_term_months !== null && attributes?.renewal_term_months !== undefined
          ? `${attributes.renewal_term_months} months`
          : "Not found",
      clause: renewalClause,
    },
    {
      title: "Non-renewal Notice",
      icon: <Clock className="size-3.5" aria-hidden="true" />,
      value:
        attributes?.non_renewal_notice_days !== null && attributes?.non_renewal_notice_days !== undefined
          ? `${attributes.non_renewal_notice_days} days`
          : "Not found",
      clause: renewalClause,
    },
    {
      title: "Liability Cap",
      icon: <Shield className="size-3.5" aria-hidden="true" />,
      value: attributes?.liability_cap
        ? typeof attributes.liability_cap === "object"
          ? (attributes.liability_cap as { description?: string; amount?: string }).description ||
            (attributes.liability_cap as { amount?: string }).amount ||
            "Specified in contract"
          : String(attributes.liability_cap)
        : "Not found",
      clause: liabilityClause,
    },
    {
      title: "Non-compete Duration",
      icon: <Clock className="size-3.5" aria-hidden="true" />,
      value:
        attributes?.non_compete_duration_months !== null &&
        attributes?.non_compete_duration_months !== undefined
          ? `${attributes.non_compete_duration_months} months`
          : "Not found",
      clause: nonCompeteClause,
    },
    {
      title: "Payment Terms",
      icon: <DollarSign className="size-3.5" aria-hidden="true" />,
      value:
        attributes?.payment_terms_days !== null && attributes?.payment_terms_days !== undefined
          ? `Net ${attributes.payment_terms_days} days`
          : "Not found",
      clause: paymentClause,
    },
  ];

  const foundCount = terms.filter((t) => t.value !== "Not found").length;

  return (
    <div className="h-full overflow-y-auto p-4">
      <div className="mb-4 flex items-end justify-between gap-3">
        <div>
          <Kicker>Key terms</Kicker>
          <p className="mt-1 text-sm text-[var(--text-secondary)]">Business and legal terms extracted from the contract.</p>
        </div>
        <span className="shrink-0 font-mono text-[11px] tabular-nums text-[var(--text-muted)]">
          {foundCount}/{terms.length} found
        </span>
      </div>

      <dl className="grid grid-cols-1 gap-px overflow-hidden rounded-xs border border-[var(--border-subtle)] bg-[var(--border-subtle)] sm:grid-cols-2">
        {terms.map((term) => {
          const isFound = term.value !== "Not found";
          const page = term.clause?.page_start ?? null;

          return (
            <div key={term.title} className="flex flex-col gap-2 bg-[var(--bg-card)] p-4">
              <dt className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 font-mono text-[10.5px] font-semibold uppercase tracking-[1.2px] text-[var(--text-muted)]">
                  {term.icon}
                  {term.title}
                </span>
                {term.clause && (
                  <span className="font-mono text-[10.5px] text-[var(--text-muted)]">
                    § {term.clause.clause_id || term.clause.order_idx + 1}
                  </span>
                )}
              </dt>
              <dd className="flex items-baseline justify-between gap-2">
                <span
                  className={cn(
                    "text-sm",
                    isFound ? "font-semibold text-[var(--text-primary)]" : "italic text-[var(--text-muted)]",
                  )}
                >
                  {term.value}
                </span>
                {isFound && page && (
                  <button
                    type="button"
                    onClick={() => onSelectPage(page)}
                    aria-label={`Show ${term.title} on page ${page}`}
                    className="inline-flex shrink-0 cursor-pointer items-center gap-1 rounded-xs font-mono text-[10.5px] uppercase tracking-wider text-[var(--accent)] hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]"
                  >
                    p. {page}
                    <ArrowRight className="size-3" aria-hidden="true" />
                  </button>
                )}
              </dd>
            </div>
          );
        })}
      </dl>
    </div>
  );
}
