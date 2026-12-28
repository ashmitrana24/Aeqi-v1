import React from "react";
import Link from "next/link";
import { CONTACT_EMAIL, FOOTER_LINKS } from "@/lib/constants/site-nav";
import { ContractBlueprint } from "./ContractBlueprint";
// Hidden until Aeqi has its own accounts: import { XTwitterIcon, LinkedInIcon } from "./Icons";

const FOCUS = "focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-blue-03";

/** A drawing of a contract, one row of links and one sentence. */
export function Footer() {
  return (
    <footer
      id="footer"
      className="flex w-full gap-px bg-stone-200 text-stone-900 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]"
    >
      {/* Side gutter left */}
      <div className="hidden h-full bg-stone-50 md:block" />

      <div className="flex w-full min-w-0 flex-col gap-px bg-stone-200">
        {/* The drawing is cut off by the line below it. On phones only its centre shows. */}
        <div className="flex justify-center overflow-hidden bg-stone-50 pt-14 md:px-10 md:pt-16 lg:pt-20">
          <ContractBlueprint className="w-[760px] shrink-0 md:w-full md:max-w-[1120px] md:shrink" />
        </div>

        <div className="flex flex-col bg-stone-50 px-6 pt-6 pb-8 md:px-10 md:pt-10 lg:px-12">
          <nav aria-label="Footer">
            <ul className="grid grid-cols-3 font-mono text-[13px] uppercase tracking-[0.84px] md:flex md:justify-between">
              {FOOTER_LINKS.map(({ name, href }) => (
                <li key={href}>
                  <Link
                    href={href}
                    className={`inline-flex min-h-11 items-center text-stone-600 underline-offset-[6px] transition-colors hover:text-stone-950 hover:underline ${FOCUS}`}
                  >
                    {name}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>

          <div className="mt-8 flex flex-col gap-8 md:mt-10 xl:flex-row xl:items-end xl:justify-between">
            <p className="text-[clamp(28px,9vw,68px)] leading-none font-normal tracking-[-0.045em] whitespace-nowrap">
              Read before you sign.
            </p>
            <div className="flex flex-col gap-6 sm:flex-row sm:items-end sm:justify-between xl:gap-16">
              <p className="font-mono text-[13px] leading-[1.6]">
                <span className="block uppercase tracking-[0.84px] text-stone-500">Contact</span>
                <a
                  href={`mailto:${CONTACT_EMAIL}`}
                  className={`-my-3 inline-block py-3 underline-offset-4 transition-colors hover:text-blue-03 hover:underline ${FOCUS}`}
                >
                  {CONTACT_EMAIL}
                </a>
              </p>
              <Link
                href="/login"
                className={`group flex h-12 w-full items-center justify-center gap-2 rounded-md border-x border-t border-b-2 border-stone-950 bg-stone-900 px-5 font-mono text-[13px] uppercase tracking-[0.84px] text-stone-50 shadow-xs transition-all hover:bg-stone-800 hover:text-stone-200 active:translate-y-[1px] active:border-b sm:w-[220px] ${FOCUS}`}
              >
                Get started
                <span aria-hidden="true" className="transition-transform group-hover:translate-x-0.5">
                  &rarr;
                </span>
              </Link>
            </div>
          </div>

          <div className="mt-10 flex flex-col gap-2 border-t border-stone-200 pt-6 text-[13px] leading-relaxed text-stone-500 sm:flex-row sm:justify-between">
            <p>&copy; 2026 Aeqi. All rights reserved.</p>
            <p>Aeqi flags items for human review. It is not legal advice.</p>
            {
            // HIDDEN until Aeqi has its own accounts. These went to the X and LinkedIn home pages.
            // <a
            //   href="https://twitter.com"
            //   target="_blank"
            //   rel="noopener noreferrer"
            //   aria-label="Twitter / X"
            //   className="transition-colors hover:text-stone-900"
            // >
            //   <XTwitterIcon className="size-4" />
            // </a>
            // <a
            //   href="https://linkedin.com"
            //   target="_blank"
            //   rel="noopener noreferrer"
            //   aria-label="LinkedIn"
            //   className="transition-colors hover:text-stone-900"
            // >
            //   <LinkedInIcon className="size-4" />
            // </a>
            }
          </div>
        </div>
      </div>

      {/* Side gutter right */}
      <div className="hidden h-full bg-stone-50 md:block" />
    </footer>
  );
}
