"use client";

import { useCallback, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { ChatMessage, SourceCitation } from "@/types";

const DEFAULT_MAX_HISTORY = 8;

function makeId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export function useChat(documentId: string | null) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [streaming, setStreaming] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  const sendMessage = useCallback(
    async (text: string) => {
      const question = text.trim();
      if (!question || streaming) return;

      const userMessage: ChatMessage = {
        id: makeId(),
        role: "user",
        content: question,
      };
      const assistantMessage: ChatMessage = {
        id: makeId(),
        role: "assistant",
        content: "",
        streaming: true,
      };

      const history = messages
        .filter((message) => message.content)
        .slice(-DEFAULT_MAX_HISTORY)
        .map((message) => ({ role: message.role, content: message.content }));

      setMessages((prev) => [...prev, userMessage, assistantMessage]);
      setStreaming(true);

      const controller = new AbortController();
      abortRef.current = controller;

      try {
        await api.streamChat(
          {
            document_id: documentId,
            question,
            history,
          },
          {
            onSources: (sources: SourceCitation[]) => {
              setMessages((prev) =>
                prev.map((message) =>
                  message.id === assistantMessage.id
                    ? { ...message, sources }
                    : message,
                ),
              );
            },
            onToken: (token: string) => {
              setMessages((prev) =>
                prev.map((message) =>
                  message.id === assistantMessage.id
                    ? { ...message, content: message.content + token }
                    : message,
                ),
              );
            },
            onDone: (answer: string, sources: SourceCitation[]) => {
              setMessages((prev) =>
                prev.map((message) =>
                  message.id === assistantMessage.id
                    ? {
                        ...message,
                        content: answer || message.content,
                        sources,
                        streaming: false,
                      }
                    : message,
                ),
              );
            },
            onError: (message: string) => {
              setMessages((prev) =>
                prev.map((current) =>
                  current.id === assistantMessage.id
                    ? {
                        ...current,
                        content: message,
                        error: true,
                        streaming: false,
                      }
                    : current,
                ),
              );
            },
          },
          controller.signal,
        );
      } catch (err) {
        if ((err as Error).name === "AbortError") {
          setMessages((prev) =>
            prev.map((message) =>
              message.id === assistantMessage.id
                ? { ...message, streaming: false }
                : message,
            ),
          );
        } else {
          setMessages((prev) =>
            prev.map((message) =>
              message.id === assistantMessage.id
                ? {
                    ...message,
                    content: "Something went wrong. Please try again.",
                    error: true,
                    streaming: false,
                  }
                : message,
            ),
          );
        }
      } finally {
        setStreaming(false);
        abortRef.current = null;
      }
    },
    [documentId, messages, streaming],
  );

  const stopStreaming = useCallback(() => {
    abortRef.current?.abort();
  }, []);

  const clearHistory = useCallback(() => setMessages([]), []);

  return { messages, streaming, sendMessage, stopStreaming, clearHistory };
}