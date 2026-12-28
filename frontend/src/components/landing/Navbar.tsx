"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { AeqiLogo, ChevronDownIcon } from "./Icons";
import { api } from "@/lib/api";
import { isAppOpen } from "@/lib/app-open";
import { ABOUT_LINK, DOCS_LINK, PRICING_LINK, RESOURCE_LINKS } from "@/lib/constants/site-nav";

const DESKTOP_LINK =
  "group relative flex items-center gap-1.5 py-2 font-mono text-[14.5px] xl:text-[15px] font-medium uppercase tracking-[1px] transition-colors cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-blue-03";

/** Line under a desktop link: drawn on hover, kept for the current page. */
function Underline({ active }: { active: boolean }) {
  return (
    <span
      aria-hidden="true"
      className={`absolute inset-x-0 bottom-0.5 h-[2px] origin-left bg-blue-03 transition-transform duration-300 ${
        active ? "scale-x-100" : "scale-x-0 group-hover:scale-x-100"
      }`}
    />
  );
}

function tone(active: boolean) {
  return active ? "text-stone-900" : "text-stone-500 hover:text-blue-03";
}

function DesktopLink({ name, href, active }: { name: string; href: string; active: boolean }) {
  return (
    <Link href={href} aria-current={active ? "page" : undefined} className={`${DESKTOP_LINK} ${tone(active)}`}>
      {name}
      <Underline active={active} />
    </Link>
  );
}

function MobileLink({
  name,
  href,
  active,
  onNavigate,
}: {
  name: string;
  href: string;
  active: boolean;
  onNavigate: () => void;
}) {
  return (
    <Link
      href={href}
      onClick={onNavigate}
      aria-current={active ? "page" : undefined}
      className={`flex min-h-11 items-center border-l-2 pl-4 transition-colors ${
        active ? "border-blue-03 text-stone-900" : "border-transparent text-stone-600 hover:text-stone-900"
      }`}
    >
      {name}
    </Link>
  );
}

export function Navbar() {
  const [resourcesOpen, setResourcesOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const resourcesRef = useRef<HTMLDivElement>(null);
  const resourcesButtonRef = useRef<HTMLButtonElement>(null);
  const pathname = usePathname() ?? "/";
  const isCurrent = (href: string) => pathname === href || pathname.startsWith(`${href}/`);
  const inResources = RESOURCE_LINKS.some((item) => isCurrent(item.href));
  const closeMobileMenu = () => setMobileMenuOpen(false);

  useEffect(() => {
    if (!resourcesOpen && !mobileMenuOpen) return;
    function onKeyDown(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      if (resourcesRef.current?.contains(document.activeElement)) resourcesButtonRef.current?.focus();
      setResourcesOpen(false);
      setMobileMenuOpen(false);
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [resourcesOpen, mobileMenuOpen]);

  const { data: user } = useQuery({
    queryKey: ["auth", "me"],
    queryFn: () => api.getMe(),
    retry: false,
    enabled: isAppOpen(),
  });

  return (
    <header className="fixed top-0 left-0 right-0 z-50 flex h-16 w-full gap-px bg-stone-200 md:grid md:h-20 md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]">
      {/* Left side grid filler */}
      <div className="hidden h-full w-full bg-stone-50 md:block" />

      {/* Main navigation container */}
      <nav className="relative flex w-full items-center justify-between bg-stone-50 px-4 md:px-8">
        {/* Brand Logo on the Left */}
        <div className="flex items-center shrink-0">
          <Link href="/" aria-label="Aeqi" className="flex items-center">
            <AeqiLogo
              decorative
              animated
              logoClassName="h-7 sm:h-8 w-auto"
              className="text-stone-900"
            />
          </Link>
        </div>

        {/* Desktop Nav Links - Centered in Navbar with larger typography */}
        <div className="hidden absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 items-center gap-8 xl:gap-10 lg:flex">
          <DesktopLink {...ABOUT_LINK} active={isCurrent(ABOUT_LINK.href)} />
          {
          // HIDDEN with the customer stories section: bring both back together.
          // <Link
          //   href="#customers"
          //   className="font-mono text-[14.5px] xl:text-[15px] font-medium uppercase tracking-[1px] text-stone-500 hover:text-stone-900 transition-colors"
          // >
          //   Customers
          // </Link>
          }

          {/* Resources Dropdown */}
          <div
            ref={resourcesRef}
            className="relative"
            onPointerEnter={(event) => event.pointerType === "mouse" && setResourcesOpen(true)}
            onPointerLeave={(event) => event.pointerType === "mouse" && setResourcesOpen(false)}
            onBlur={(event) => {
              if (!event.currentTarget.contains(event.relatedTarget)) setResourcesOpen(false);
            }}
          >
            <button
              ref={resourcesButtonRef}
              type="button"
              aria-expanded={resourcesOpen}
              aria-controls="resources-menu"
              className={`${DESKTOP_LINK} ${tone(inResources || resourcesOpen)}`}
              onClick={(event) => {
                // With a mouse the menu is already open from hovering, so a click keeps it open.
                const byMouse = (event.nativeEvent as PointerEvent).pointerType === "mouse";
                setResourcesOpen(byMouse ? true : !resourcesOpen);
              }}
            >
              Resources
              <ChevronDownIcon
                className={`size-3.5 transition-transform duration-200 ${
                  resourcesOpen ? "rotate-180" : ""
                }`}
              />
              <Underline active={inResources} />
            </button>

            {resourcesOpen && (
              <div
                id="resources-menu"
                className="absolute top-full left-1/2 z-50 w-72 -translate-x-1/2 pt-3 transition-[translate,opacity] duration-200 starting:-translate-y-1 starting:opacity-0"
              >
                <ul className="flex flex-col gap-px overflow-hidden rounded-md border border-stone-300 bg-stone-200 p-px shadow-xl">
                  {RESOURCE_LINKS.map((item) => {
                    const active = isCurrent(item.href);
                    return (
                      <li key={item.name}>
                        <Link
                          href={item.href}
                          aria-current={active ? "page" : undefined}
                          onClick={() => setResourcesOpen(false)}
                          className="group relative flex flex-col gap-0.5 bg-stone-50 px-5 py-3 transition-colors hover:bg-[#eff5fd] focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-blue-03"
                        >
                          <span
                            aria-hidden="true"
                            className={`absolute inset-y-0 left-0 w-[3px] origin-top bg-blue-03 transition-transform duration-200 ${
                              active ? "scale-y-100" : "scale-y-0 group-hover:scale-y-100"
                            }`}
                          />
                          <span className="font-mono text-[12.5px] uppercase tracking-[0.9px] text-stone-900">
                            {item.name}
                          </span>
                          <span className="text-[13px] text-stone-500">{item.hint}</span>
                        </Link>
                      </li>
                    );
                  })}
                </ul>
              </div>
            )}
          </div>

          <DesktopLink {...PRICING_LINK} active={isCurrent(PRICING_LINK.href)} />
          <DesktopLink {...DOCS_LINK} active={isCurrent(DOCS_LINK.href)} />
        </div>

        {/* Action Button & Mobile Menu Toggle on the Right */}
        <div className="flex items-center gap-3 shrink-0">
          <Link
            href={user ? "/app" : "/login"}
            className="flex h-10 items-center justify-center rounded-md border-x border-t border-b-2 border-stone-600 bg-stone-50 px-4 py-2 font-mono text-[12.5px] uppercase tracking-[0.85px] text-stone-800 shadow-xs transition-all hover:border-blue-03 hover:bg-blue-01 hover:text-blue-03 active:translate-y-[1px] active:border-b"
          >
            {user ? "Open app" : "Get started"}
          </Link>

          <button
            type="button"
            aria-label="Toggle menu"
            aria-expanded={mobileMenuOpen}
            aria-controls="mobile-menu"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="flex size-9.5 items-center justify-center rounded-md border-x border-t border-b-2 border-stone-600 bg-stone-50 text-stone-800 shadow-xs hover:bg-stone-100 lg:hidden"
          >
            <div className="relative size-4 flex flex-col justify-center gap-1">
              <span
                className={`block h-[1.5px] w-full bg-stone-800 transition-transform ${
                  mobileMenuOpen ? "rotate-45 translate-y-[2.5px]" : ""
                }`}
              />
              <span
                className={`block h-[1.5px] w-full bg-stone-800 transition-transform ${
                  mobileMenuOpen ? "-rotate-45 -translate-y-[2.5px]" : ""
                }`}
              />
            </div>
          </button>
        </div>
      </nav>

      {/* Right side grid filler */}
      <div className="hidden h-full w-full bg-stone-50 md:block" />

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div
          id="mobile-menu"
          className="absolute top-full left-0 flex max-h-[calc(100dvh-4rem)] w-full flex-col overflow-y-auto border-y border-stone-300 bg-stone-50 px-5 py-5 font-mono text-[13px] uppercase tracking-[0.9px] shadow-xl transition-[translate,opacity] duration-200 starting:-translate-y-2 starting:opacity-0 lg:hidden"
        >
          <MobileLink {...ABOUT_LINK} active={isCurrent(ABOUT_LINK.href)} onNavigate={closeMobileMenu} />
          {
          // HIDDEN with the customer stories section: bring both back together.
          // <Link
          //   href="#customers"
          //   onClick={() => setMobileMenuOpen(false)}
          //   className="text-stone-600 hover:text-stone-900 py-1"
          // >
          //   Customers
          // </Link>
          }
          <MobileLink {...PRICING_LINK} active={isCurrent(PRICING_LINK.href)} onNavigate={closeMobileMenu} />
          <MobileLink {...DOCS_LINK} active={isCurrent(DOCS_LINK.href)} onNavigate={closeMobileMenu} />
          <p className="mt-3 border-t border-stone-200 pt-4 pb-1 pl-4 font-sans text-[13px] normal-case tracking-normal text-stone-500">
            Resources
          </p>
          {RESOURCE_LINKS.map(({ name, href }) => (
            <MobileLink key={href} name={name} href={href} active={isCurrent(href)} onNavigate={closeMobileMenu} />
          ))}
        </div>
      )}
    </header>
  );
}
