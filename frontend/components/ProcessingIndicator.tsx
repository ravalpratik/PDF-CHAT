import { Loader2 } from "lucide-react";

interface ProcessingIndicatorProps {
  filename: string;
  message?: string;
}

export function ProcessingIndicator({
  filename,
  message = "Processing…",
}: ProcessingIndicatorProps) {
  return (
    <div className="flex items-center gap-2 text-xs text-gray-500 dark:text-gray-400">
      <Loader2 className="h-3.5 w-3.5 animate-spin text-brand-500" />
      <span className="truncate">
        {message} <span className="font-medium">{filename}</span>
      </span>
    </div>
  );
}