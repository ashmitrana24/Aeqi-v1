"use client";

import React, { useEffect, useState } from "react";
import { FOCUS } from "./SiteShell";

/** Side menu of the docs. Marks the section being read. */
export function DocsNav({ sections }: { sections: { id: string; title: string }[] }) {
  const [current, setCurrent] = useState(sections[0].id);

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.find((entry) => entry.isIntersecting);
        if (visible) setCurrent(visible.target.id);
      },
      { rootMargin: "-20% 0px -75% 0px" },
    );
    for (const { id } of sections) {
      const el = document.getElementById(id);
      if (el) observer.observe(el);
    }
    return () => observer.disconnect();
  }, [sections]);

  return (
    <nav aria-label="Docs" className="lg:sticky lg:top-28">
      <ul className="grid grid-cols-2 gap-x-4 sm:grid-cols-3 lg:grid-cols-1">
        {sections.map(({ id, title }) => {
          const active = current === id;
          return (
            <li key={id}>
              <a
                href={`#${id}`}
                aria-current={active ? "location" : undefined}
                className={`relative block py-2 pl-4 text-[14.5px] transition-colors ${FOCUS} ${
                  active ? "font-medium text-(--hue-ink)" : "text-stone-600 hover:text-(--hue-ink)"
                }`}
              >
                <span aria-hidden="true" className="absolute inset-y-0 left-0 w-px bg-(--hue-line)" />
                <span
                  aria-hidden="true"
                  className={`absolute inset-y-1 left-0 w-[3px] bg-blue-03 transition-transform duration-300 ${
                    active ? "scale-y-100" : "scale-y-0"
                  }`}
                />
                {title}
              </a>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
