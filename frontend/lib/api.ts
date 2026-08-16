import type {
  ChatRequest,
  ChatStreamHandlers,
  DocumentInfo,
  SourceCitation,
} from "@/types";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function parseError(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (body?.detail) {
      if (typeof body.detail === "string") return body.detail;
      if (Array.isArray(body.detail)) {
        return body.detail
          .map((detail: { msg?: string }) => detail.msg ?? JSON.stringify(detail))
          .join("; ");
      }
    }
  } catch {
    // Response body was not JSON; fall back to a generic message.
  }
  return `Request failed with status ${res.status}.`;
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) throw new ApiError(res.status, await parseError(res));
  return (await res.json()) as T;
}

export const api = {
  async listDocuments(): Promise<DocumentInfo[]> {
    const res = await fetch(`${API_BASE_URL}/api/documents`);
    return handleResponse(res);
  },

  uploadDocument(
    file: File,
    onProgress?: (percent: number) => void,
  ): Promise<DocumentInfo> {
    return new Promise((resolve, reject) => {
      const formData = new FormData();
      formData.append("file", file);

      const xhr = new XMLHttpRequest();
      xhr.open("POST", `${API_BASE_URL}/api/documents/upload`);

      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable && onProgress) {
          onProgress(Math.round((event.loaded / event.total) * 100));
        }
      };

      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(JSON.parse(xhr.responseText) as DocumentInfo);
          return;
        }
        let message = `Upload failed with status ${xhr.status}.`;
        try {
          const body = JSON.parse(xhr.responseText);
          if (body?.detail) message = body.detail;
        } catch {
          // Keep the generic message.
        }
        reject(new ApiError(xhr.status, message));
      };

      xhr.onerror = () => reject(new ApiError(0, "Network error while uploading."));
      xhr.onabort = () => reject(new ApiError(0, "Upload was aborted."));
      xhr.send(formData);
    });
  },

  async deleteDocument(documentId: string): Promise<void> {
    const res = await fetch(`${API_BASE_URL}/api/documents/${documentId}`, {
      method: "DELETE",
    });
    if (!res.ok) throw new ApiError(res.status, await parseError(res));
  },

  async streamChat(
    request: ChatRequest,
    handlers: ChatStreamHandlers,
    signal?: AbortSignal,
  ): Promise<void> {
    let res: Response;
    try {
      res = await fetch(`${API_BASE_URL}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(request),
        signal,
      });
    } catch (err) {
      if ((err as Error).name === "AbortError") throw err;
      handlers.onError?.("Could not reach the backend. Is it running?");
      return;
    }

    if (!res.ok || !res.body) {
      handlers.onError?.(await parseError(res).catch(() => "Chat failed."));
      return;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const events = buffer.split("\n\n");
      buffer = events.pop() ?? "";
      for (const raw of events) {
        parseEvent(raw, handlers);
      }
    }
    if (buffer.trim()) parseEvent(buffer, handlers);
  },
};

function parseEvent(raw: string, handlers: ChatStreamHandlers) {
  let event = "";
  const dataLines: string[] = [];

  for (const line of raw.split("\n")) {
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
  }

  if (!dataLines.length) return;

  let data: {
    token?: string;
    sources?: SourceCitation[];
    answer?: string;
    message?: string;
  };
  try {
    data = JSON.parse(dataLines.join("\n"));
  } catch {
    return;
  }

  switch (event) {
    case "start":
      handlers.onStart?.();
      break;
    case "sources":
      handlers.onSources?.(data.sources ?? []);
      break;
    case "token":
      handlers.onToken?.(data.token ?? "");
      break;
    case "done":
      handlers.onDone?.(data.answer ?? "", data.sources ?? []);
      break;
    case "error":
      handlers.onError?.(data.message ?? "An unexpected error occurred.");
      break;
  }
}