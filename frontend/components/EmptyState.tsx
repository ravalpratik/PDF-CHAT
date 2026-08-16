import { FilePlus2, MessageSquareText } from "lucide-react";

interface EmptyStateProps {
  hasDocuments: boolean;
  onUpload?: () => void;
}

export function EmptyState({ hasDocuments, onUpload }: EmptyStateProps) {
  return (
    <div className="flex h-full flex-col items-center justify-center gap-4 p-8 text-center">
      <div className="rounded-2xl bg-brand-100 p-4 dark:bg-brand-950">
        <MessageSquareText className="h-10 w-10 text-brand-600 dark:text-brand-400" />
      </div>
      <div>
        <h2 className="text-xl font-semibold text-gray-900 dark:text-gray-100">
          Chat with your PDFs
        </h2>
        <p className="mx-auto mt-2 max-w-md text-sm leading-relaxed text-gray-500 dark:text-gray-400">
          {hasDocuments
            ? "Select a document on the left and start asking questions. Answers are grounded in your uploaded PDFs with page-level citations."
            : "Upload a PDF to get started. Your documents are indexed locally and every answer cites its source."}
        </p>
      </div>
      {!hasDocuments && onUpload && (
        <button
          type="button"
          onClick={onUpload}
          className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-brand-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 dark:focus-visible:ring-offset-gray-950"
        >
          <FilePlus2 className="h-4 w-4" />
          Upload a PDF
        </button>
      )}
    </div>
  );
}