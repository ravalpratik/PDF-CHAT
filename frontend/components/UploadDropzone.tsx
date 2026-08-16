"use client";

import {
  forwardRef,
  useCallback,
  useImperativeHandle,
  useRef,
  useState,
} from "react";
import { Loader2, UploadCloud } from "lucide-react";
import { ErrorMessage } from "@/components/ErrorMessage";

const MAX_SIZE_MB = Number(
  process.env.NEXT_PUBLIC_MAX_UPLOAD_SIZE_MB ?? 50,
);

export interface UploadDropzoneHandle {
  openPicker: () => void;
}

interface UploadDropzoneProps {
  onFiles: (files: File[]) => void;
  uploading: boolean;
  progress: number | null;
}

export const UploadDropzone = forwardRef<
  UploadDropzoneHandle,
  UploadDropzoneProps
>(function UploadDropzone({ onFiles, uploading, progress }, ref) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useImperativeHandle(ref, () => ({
    openPicker: () => inputRef.current?.click(),
  }));

  const validate = useCallback((files: File[]): File[] => {
    const pdfs = files.filter(
      (file) =>
        file.type === "application/pdf" ||
        file.name.toLowerCase().endsWith(".pdf"),
    );
    if (pdfs.length !== files.length) {
      setError("Only PDF files are allowed.");
      return [];
    }
    const oversized = pdfs.find((file) => file.size > MAX_SIZE_MB * 1024 * 1024);
    if (oversized) {
      setError(`"${oversized.name}" exceeds the ${MAX_SIZE_MB} MB limit.`);
      return [];
    }
    if (!pdfs.length) {
      setError("Please choose a PDF file.");
      return [];
    }
    setError(null);
    return pdfs;
  }, []);

  const handleFiles = useCallback(
    (fileList: FileList | File[]) => {
      if (uploading) return;
      const accepted = validate(Array.from(fileList));
      if (accepted.length) onFiles(accepted);
    },
    [onFiles, uploading, validate],
  );

  return (
    <div className="space-y-2">
      <div
        role="button"
        tabIndex={0}
        aria-label="Upload PDF files"
        onClick={() => !uploading && inputRef.current?.click()}
        onKeyDown={(event) => {
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            if (!uploading) inputRef.current?.click();
          }
        }}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          handleFiles(event.dataTransfer.files);
        }}
        className={`flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed p-4 text-center transition focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 ${
          dragging
            ? "border-brand-500 bg-brand-50 dark:bg-brand-950/40"
            : "border-gray-300 hover:border-brand-400 dark:border-gray-700 dark:hover:border-brand-500"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf,.pdf"
          multiple
          className="sr-only"
          onChange={(event) => {
            if (event.target.files) handleFiles(event.target.files);
            event.target.value = "";
          }}
        />
        {uploading ? (
          <Loader2 className="h-6 w-6 animate-spin text-brand-500" />
        ) : (
          <UploadCloud className="h-6 w-6 text-brand-500" />
        )}
        <div className="text-xs text-gray-600 dark:text-gray-300">
          {uploading ? (
            <span className="font-medium">
              Uploading…{" "}
              {progress !== null ? (
                <span className="text-brand-500">{progress}%</span>
              ) : null}
            </span>
          ) : (
            <span>
              Drag &amp; drop PDFs here or{" "}
              <span className="font-medium text-brand-500 underline">
                browse
              </span>
            </span>
          )}
        </div>
      </div>

      {uploading && progress !== null && (
        <div
          className="h-1 overflow-hidden rounded-full bg-gray-200 dark:bg-gray-700"
          role="progressbar"
          aria-valuenow={progress}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <div
            className="h-full bg-brand-500 transition-all"
            style={{ width: `${progress}%` }}
          />
        </div>
      )}

      {error && <ErrorMessage message={error} onDismiss={() => setError(null)} />}
    </div>
  );
});