import React from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { BlogFigure } from "@/components/site/BlogFigures";
import { Band, ButtonLink, FOCUS, NextStep, Panel, SitePage, Spacer } from "@/components/site/SiteShell";
import { POSTS, formatDate, getPost, readingMinutes } from "@/lib/constants/blog";

export const dynamicParams = false;

export function generateStaticParams() {
  return POSTS.map(({ slug }) => ({ slug }));
}

type Props = { params: Promise<{ slug: string }> };

export async function generateMetadata({ params }: Props) {
  const post = getPost((await params).slug);
  return post ? { title: `${post.title} — Aeqi`, description: post.summary } : {};
}

export default async function PostPage({ params }: Props) {
  const post = getPost((await params).slug);
  if (!post) notFound();
  const others = POSTS.filter(({ slug }) => slug !== post.slug);

  return (
    <SitePage hue="sage">
      <Band>
        <div className="grid grid-cols-1 gap-px bg-stone-200 lg:grid-cols-[minmax(0,1fr)_320px]">
          <Panel className="lg:px-16 lg:py-16">
            <article className="mx-auto flex max-w-[680px] flex-col gap-6">
              <header className="flex flex-col gap-5 border-b border-stone-200 pb-8">
                <Link
                  href="/blog"
                  className={`inline-flex w-fit items-center gap-1.5 text-[14px] text-stone-500 transition-colors hover:text-stone-900 ${FOCUS}`}
                >
                  <ArrowLeft aria-hidden="true" className="size-4" />
                  All posts
                </Link>
                <h1 className="text-[32px] font-normal leading-[1.14] tracking-[-0.03em] text-stone-900 sm:text-[42px]">
                  {post.title}
                </h1>
                <p className="text-[14px] text-stone-500">
                  <time dateTime={post.date}>{formatDate(post.date)}</time>, {readingMinutes(post)} min read
                </p>
              </header>
              {post.blocks.map((block, index) => {
                switch (block.kind) {
                  case "h":
                    return (
                      <h2 key={index} className="mt-4 text-[23px] font-normal leading-tight tracking-[-0.02em] text-stone-900">
                        {block.text}
                      </h2>
                    );
                  case "list":
                    return (
                      <ul key={index} className="flex flex-col gap-3">
                        {block.items.map((item) => (
                          <li key={item} className="relative pl-6 text-[17px] leading-[1.7] text-stone-700">
                            <span aria-hidden="true" className="absolute top-[13px] left-0 size-1.5 bg-blue-03" />
                            {item}
                          </li>
                        ))}
                      </ul>
                    );
                  case "figure":
                    return <BlogFigure key={index} id={block.id} />;
                  default:
                    return (
                      <p key={index} className="text-[17px] leading-[1.75] text-stone-700">
                        {block.text}
                      </p>
                    );
                }
              })}
            </article>
          </Panel>
          <Panel tone="bg-(--hue-wash)" className="lg:px-8 lg:py-16">
            <div className="lg:sticky lg:top-28">
              <h2 className="text-[14px] font-medium text-stone-900">More posts</h2>
              <ul className="mt-4 flex flex-col gap-px border-y border-stone-200 bg-stone-200">
                {others.map((other) => (
                  <li key={other.slug} className="bg-(--hue-wash)">
                    <Link
                      href={`/blog/${other.slug}`}
                      className={`block py-4 text-[15px] leading-snug text-stone-700 transition-colors hover:text-blue-03 ${FOCUS}`}
                    >
                      {other.title}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          </Panel>
        </div>
      </Band>
      <Spacer />
      <NextStep title="Try the checks on a contract with known problems.">
        <ButtonLink href="/samples">Sample contracts</ButtonLink>
        <ButtonLink href="/benchmarks" variant="secondary">
          Benchmarks
        </ButtonLink>
      </NextStep>
    </SitePage>
  );
}
