"use client";

import React, { useState } from "react";
import { Folder, FolderOpen } from "lucide-react";
import { SOURCE_FOLDERS } from "@/lib/constants/source-folders";
import { FOCUS, Panel, REPO_URL } from "./SiteShell";
import { bringIntoView } from "./bringIntoView";
import { useTabKeys } from "./useTabKeys";

/** The main folders of the repository and what each one does. */
export function SourceExplorer() {
  const [index, setIndex] = useState(0);
  const folder = SOURCE_FOLDERS[index];
  const keys = useTabKeys(SOURCE_FOLDERS.length, setIndex);

  return (
    <div className="grid grid-cols-1 gap-px bg-stone-200 lg:grid-cols-2">
      <div role="tablist" aria-orientation="vertical" aria-label="Folders" className="flex flex-col gap-px bg-stone-200">
        {SOURCE_FOLDERS.map((item, i) => {
          const active = i === index;
          const Icon = active ? FolderOpen : Folder;
          return (
            <button
              key={item.path}
              ref={keys.setRef(i)}
              type="button"
              role="tab"
              id={`folder-${i}`}
              aria-selected={active}
              aria-controls="folder-panel"
              tabIndex={active ? 0 : -1}
              onClick={() => {
                setIndex(i);
                bringIntoView("folder-detail-area");
              }}
              onKeyDown={(event) => keys.onKeyDown(event, i)}
              className={`flex min-h-12 cursor-pointer items-center gap-3 px-6 py-3 text-left font-mono text-[13px] transition-colors md:px-8 ${FOCUS} focus-visible:-outline-offset-2 ${
                active ? "bg-white text-stone-900" : "bg-stone-50 text-stone-600 hover:bg-white hover:text-stone-900"
              }`}
            >
              <Icon aria-hidden="true" className={`size-4 shrink-0 ${active ? "text-blue-03" : "text-stone-400"}`} strokeWidth={1.5} />
              <span className="min-w-0 break-words">{item.name}</span>
            </button>
          );
        })}
      </div>
      <Panel id="folder-detail-area" className="flex flex-col justify-center">
        <div className="pointer-events-none absolute inset-0 bg-grid-stone" />
        <div
          key={folder.path}
          id="folder-panel"
          role="tabpanel"
          aria-labelledby={`folder-${index}`}
          className="relative z-10 flex flex-col gap-4 transition-[translate,opacity] duration-300 starting:translate-x-2 starting:opacity-0"
        >
          <h3 className="text-[24px] font-normal leading-tight tracking-[-0.02em] text-stone-900">{folder.title}</h3>
          <p className="max-w-lg text-[15px] font-light leading-relaxed text-stone-600">{folder.text}</p>
          <a
            href={`${REPO_URL}/tree/main/${folder.path}`}
            target="_blank"
            rel="noopener noreferrer"
            className={`w-fit break-all font-mono text-[13px] text-blue-03 underline underline-offset-4 hover:text-blue-04 ${FOCUS}`}
          >
            {folder.path}
          </a>
        </div>
      </Panel>
    </div>
  );
}
