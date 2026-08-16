export type DocumentStatus = "processing" | "processed" | "failed";

export interface DocumentInfo {
  id: string;
  filename: string;
  page_count: number | null;
  chunk_count: number | null;
  status: DocumentStatus;
  error: string | null;
  size_bytes: number;
  created_at: string;
}

export interface SourceCitation {
  document_id: string;
  filename: string;
  page: number;
  chunk_id: string;
  snippet: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: SourceCitation[];
  error?: boolean;
  streaming?: boolean;
}

export interface ChatRequest {
  document_id: string | null;
  question: string;
  history: { role: "user" | "assistant"; content: string }[];
}

export interface ChatStreamHandlers {
  onStart?: () => void;
  onSources?: (sources: SourceCitation[]) => void;
  onToken?: (token: string) => void;
  onDone?: (answer: string, sources: SourceCitation[]) => void;
  onError?: (message: string) => void;
}