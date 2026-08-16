"use client";

import {
  AlertTriangle,
  FileText,
  Loader2,
  Trash2,
  Wifi,
} from "lucide-react";
import type { DocumentInfo } from "@/types";
import { ProcessingIndicator } from "@/components/ProcessingIndicator";

interface DocumentListProps {
  documents: DocumentInfo[];
  selectedDocumentId: string | null;
  isLoading: boolean;
  isError: boolean;
  onSelect: (documentId: string | null) => void;
  onDelete: (documentId: string) => void;
}

function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function DocumentList({
  documents,
  selectedDocumentId,
  isLoading,
  isError,
  onSelect,
  onDelete,
}: DocumentListProps) {
  if (isLoading) {
    return (
      <div className="flex items-center justify-center gap-2 py-8 text-sm text-gray-500 dark:text-gray-400">
        <Loader2 className="h-4 w-4 animate-spin" />
        Loading documents…
      </div>
    );
  }

  if (isError) {
    return (
      <div className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700 dark:border-red-900 dark:bg-red-950/50 dark:text-red-300">
        <Wifi className="h-4 w-4 shrink-0" />
        Could not load documents. Check the backend.
      </div>
    );
  }

  const processing = documents.filter(
    (document) => document.status === "processing",
  );
  const processed = documents.filter(
    (document) => document.status !== "processing",
  );

  return (
    <nav aria-label="Documents" className="space-y-3">
      <div>
        <button
          type="button"
          onClick={() => onSelect(null)}
          className={`flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm transition ${
            selectedDocumentId === null
              ? "bg-brand-600 font-medium text-white"
              : "text-gray-700 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-800"
          }`}
        >
          <Wifi className="h-4 w-4 shrink-0" />
          <span className="truncate">All documents</span>
        </button>
      </div>

      {processing.length > 0 && (
        <div className="rounded-lg border border-gray-200 p-3 text-xs dark:border-gray-700">
          <ProcessingIndicator filename="" message="Processing uploads…" />
          {processing.map((document) => (
            <div
              key={document.id}
              className="mt-2 flex items-center gap-2 text-gray-600 dark:text-gray-400"
            >
              <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin text-brand-500" />
              <span className="truncate">{document.filename}</span>
            </div>
          ))}
        </div>
      )}

      {processed.length === 0 && processing.length === 0 && (
        <p className="px-3 text-xs text-gray-500 dark:text-gray-400">
          No documents yet. Upload a PDF to get started.
        </p>
      )}

      <ul className="space-y-1">
        {processed.map((document) => {
          const selected = document.id === selectedDocumentId;
          const failed = document.status === "failed";
          return (
            <li key={document.id}>
              <div
                className={`group flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm transition ${
                  selected
                    ? "bg-brand-600 text-white"
                    : "text-gray-700 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-800"
                }`}
              >
                <button
                  type="button"
                  onClick={() => onSelect(document.id)}
                  className="flex min-w-0 flex-1 items-center gap-2"
                  aria-pressed={selected}
                >
                  {failed ? (
                    <AlertTriangle
                      className="h-4 w-4 shrink-0 text-red-400"
                      aria-hidden
                    />
                  ) : (
                    <FileText
                      className="h-4 w-4 shrink-0"
                      aria-hidden
                    />
                  )}
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-medium">
                      {document.filename}
                    </span>
                    <span
                      className={`block text-[11px] ${
                        selected
                          ? "text-brand-100"
                          : "text-gray-400 dark:text-gray-500"
                      }`}
                    >
                      {document.page_count !== null
                        ? `${document.page_count} pages · `
                        : ""}
                      {formatSize(document.size_bytes)}
                      {failed ? " · failed" : ""}
                    </span>
                  </span>
                </button>
                {failed && document.error && (
                  <span
                    title={document.error}
                    className="hidden text-[11px] text-red-400 sm:block"
                  >
                    {document.error.slice(0, 60)}
                  </span>
                )}
                <button
                  type="button"
                  onClick={() => onDelete(document.id)}
                  aria-label={`Delete ${document.filename}`}
                  className={`rounded p-1 transition focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 ${
                    selected
                      ? "text-brand-100 hover:bg-brand-700"
                      : "text-gray-400 opacity-0 hover:text-red-500 group-hover:opacity-100 dark:text-gray-500 dark:hover:text-red-400"
                  }`}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}