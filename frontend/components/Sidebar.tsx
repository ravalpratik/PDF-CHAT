"use client";

import { forwardRef, useImperativeHandle, useRef } from "react";
import { FilePlus2, Loader2, Settings2 } from "lucide-react";
import type { DocumentInfo } from "@/types";
import { DocumentList } from "@/components/DocumentList";
import { ThemeToggle } from "@/components/ThemeToggle";
import {
  UploadDropzone,
  type UploadDropzoneHandle,
} from "@/components/UploadDropzone";

export interface SidebarHandle {
  openPicker: () => void;
}

interface SidebarProps {
  documents: DocumentInfo[];
  selectedDocumentId: string | null;
  documentsLoading: boolean;
  documentsError: boolean;
  uploading: boolean;
  uploadProgress: number | null;
  onSelectDocument: (documentId: string | null) => void;
  onDeleteDocument: (documentId: string) => void;
  onUploadFiles: (files: File[]) => void;
}

export const Sidebar = forwardRef<SidebarHandle, SidebarProps>(
  function Sidebar(
    {
      documents,
      selectedDocumentId,
      documentsLoading,
      documentsError,
      uploading,
      uploadProgress,
      onSelectDocument,
      onDeleteDocument,
      onUploadFiles,
    },
    ref,
  ) {
    const dropzoneRef = useRef<UploadDropzoneHandle>(null);

    useImperativeHandle(ref, () => ({
      openPicker: () => dropzoneRef.current?.openPicker(),
    }));

    return (
      <aside
        className="flex h-full w-72 shrink-0 flex-col border-r border-gray-200 bg-white dark:border-gray-800 dark:bg-gray-900"
        aria-label="Document sidebar"
      >
        <header className="flex items-center justify-between border-b border-gray-200 px-4 py-3 dark:border-gray-800">
          <div className="flex items-center gap-2">
            <Settings2
              className="h-5 w-5 text-brand-600 dark:text-brand-400"
              aria-hidden
            />
            <h1 className="text-sm font-semibold text-gray-900 dark:text-gray-100">
              PDF Chat
            </h1>
          </div>
          <ThemeToggle />
        </header>

        <div className="flex-1 space-y-4 overflow-y-auto p-4">
          <UploadDropzone
            ref={dropzoneRef}
            onFiles={onUploadFiles}
            uploading={uploading}
            progress={uploadProgress}
          />

          <DocumentList
            documents={documents}
            selectedDocumentId={selectedDocumentId}
            isLoading={documentsLoading}
            isError={documentsError}
            onSelect={onSelectDocument}
            onDelete={onDeleteDocument}
          />
        </div>

        <footer className="border-t border-gray-200 px-4 py-3 text-[11px] text-gray-400 dark:border-gray-800 dark:text-gray-500">
          <p className="flex items-center gap-1.5">
            <FilePlus2 className="h-3 w-3" aria-hidden />
            Powered by Ollama · local RAG
          </p>
          <button
            type="button"
            className="mt-1 flex items-center gap-1.5 hover:text-brand-500 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500"
            onClick={() => dropzoneRef.current?.openPicker()}
          >
            <Loader2 className="h-3 w-3" aria-hidden />
            {uploading ? "Uploading…" : "Upload another PDF"}
          </button>
        </footer>
      </aside>
    );
  },
);