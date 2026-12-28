import React from "react";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { ResultBars } from "@/components/site/ResultBars";
import { Band, ButtonLink, FOCUS, NextStep, PageHero, SitePage, Spacer } from "@/components/site/SiteShell";
import { FLAGGED_BY_TYPE, POSTS, formatDate, readingMinutes } from "@/lib/constants/blog";

export const metadata = {
  title: "Blog — Aeqi",
  description: "What we learn while building and testing Aeqi, with the numbers behind it.",
};

export default function BlogPage() {
  return (
    <SitePage hue="sage">
      <PageHero
        before="What we learn"
        highlight="testing contracts"
        intro="Short posts about what goes wrong in contracts, how Aeqi looks for it, and where it falls short."
      >
        <figure className="rounded-xs border border-stone-300 bg-white p-5 shadow-sm sm:p-7">
          <figcaption className="mb-5 text-[14px] leading-snug text-stone-700">
            Problems found in 510 public contracts. A full bar is 10%.
          </figcaption>
          <ResultBars rows={FLAGGED_BY_TYPE} axisMax={10} />
        </figure>
      </PageHero>
      <Spacer />
      <Band label="Posts">
        {POSTS.map((post) => (
          <Link
            key={post.slug}
            href={`/blog/${post.slug}`}
            className={`group relative grid gap-4 bg-stone-50 px-6 py-8 transition-colors hover:bg-(--hue-wash) md:grid-cols-[180px_minmax(0,1fr)_auto] md:items-start md:gap-8 md:px-8 lg:px-10 md:py-10 ${FOCUS} focus-visible:-outline-offset-2`}
          >
            <span
              aria-hidden="true"
              className="absolute inset-y-0 left-0 w-[3px] origin-top scale-y-0 bg-(--hue-ink) transition-transform duration-300 group-hover:scale-y-100 group-focus-visible:scale-y-100"
            />
            <span className="text-[13.5px] leading-relaxed text-stone-500">
              <time dateTime={post.date} className="block">
                {formatDate(post.date)}
              </time>
              {post.topic}, {readingMinutes(post)} min read
            </span>
            <span className="flex min-w-0 flex-col gap-2">
              <h2 className="text-[22px] font-normal leading-tight tracking-[-0.02em] text-stone-900 sm:text-[26px]">
                {post.title}
              </h2>
              <span className="text-[15px] font-light leading-relaxed text-stone-600">{post.summary}</span>
            </span>
            <ArrowUpRight
              aria-hidden="true"
              strokeWidth={1.5}
              className="hidden size-6 text-stone-400 transition-all duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-(--hue-ink) md:block"
            />
          </Link>
        ))}
      </Band>
      <Spacer />
      <NextStep title="See every result in one place, including the weak ones.">
        <ButtonLink href="/benchmarks">Benchmarks</ButtonLink>
        <ButtonLink href="/samples" variant="secondary">
          Sample contracts
        </ButtonLink>
      </NextStep>
    </SitePage>
  );
}
