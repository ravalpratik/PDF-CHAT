"use client";

import { useState } from "react";
import { BookOpen, ChevronDown } from "lucide-react";
import type { SourceCitation } from "@/types";

interface SourceCitationProps {
  source: SourceCitation;
}

export function SourceCitationCard({ source }: SourceCitationProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded-lg border border-gray-200 bg-white text-xs dark:border-gray-700 dark:bg-gray-900">
      <button
        type="button"
        onClick={() => setExpanded((current) => !current)}
        aria-expanded={expanded}
        className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left transition hover:bg-gray-50 dark:hover:bg-gray-800"
      >
        <BookOpen className="h-3.5 w-3.5 shrink-0 text-brand-500" aria-hidden />
        <span className="min-w-0 flex-1">
          <span className="block truncate font-medium text-gray-800 dark:text-gray-200">
            {source.filename}
          </span>
          <span className="block text-gray-500 dark:text-gray-400">
            page {source.page}
          </span>
        </span>
        <ChevronDown
          className={`h-4 w-4 shrink-0 text-gray-400 transition-transform ${
            expanded ? "rotate-180" : ""
          }`}
          aria-hidden
        />
      </button>
      {expanded && (
        <div className="border-t border-gray-200 px-3 py-2 text-gray-600 dark:border-gray-700 dark:text-gray-300">
          <p className="leading-relaxed">{source.snippet}</p>
          <p className="mt-2 font-mono text-[10px] text-gray-400 dark:text-gray-500">
            chunk {source.chunk_id.slice(0, 8)} · doc {source.document_id.slice(0, 8)}
          </p>
        </div>
      )}
    </div>
  );
}