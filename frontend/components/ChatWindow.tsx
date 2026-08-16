"use client";

import { useEffect, useRef } from "react";
import { Eraser } from "lucide-react";
import type { ChatMessage as ChatMessageType } from "@/types";
import { ChatMessage } from "@/components/ChatMessage";
import { ChatInput } from "@/components/ChatInput";
import { EmptyState } from "@/components/EmptyState";

interface ChatWindowProps {
  messages: ChatMessageType[];
  streaming: boolean;
  selectedDocumentId: string | null;
  hasDocuments: boolean;
  onSubmit: (question: string) => void;
  onStop: () => void;
  onClear: () => void;
  onOpenPicker: () => void;
}

export function ChatWindow({
  messages,
  streaming,
  selectedDocumentId,
  hasDocuments,
  onSubmit,
  onStop,
  onClear,
  onOpenPicker,
}: ChatWindowProps) {
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const element = scrollRef.current;
    if (element) element.scrollTop = element.scrollHeight;
  }, [messages]);

  return (
    <div className="flex h-full min-w-0 flex-1 flex-col">
      <header className="flex items-center justify-between border-b border-gray-200 px-6 py-3 dark:border-gray-800">
        <div>
          <h2 className="text-sm font-semibold text-gray-900 dark:text-gray-100">
            {selectedDocumentId
              ? "Chatting with a document"
              : "Chatting with all documents"}
          </h2>
          <p className="text-xs text-gray-500 dark:text-gray-400">
            {selectedDocumentId
              ? "Answers are grounded in the selected PDF."
              : "Answers are grounded in all uploaded PDFs."}
          </p>
        </div>
        {messages.length > 0 && (
          <button
            type="button"
            onClick={onClear}
            className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs text-gray-500 transition hover:bg-gray-100 hover:text-gray-700 dark:text-gray-400 dark:hover:bg-gray-800 dark:hover:text-gray-200"
          >
            <Eraser className="h-3.5 w-3.5" aria-hidden />
            Clear chat
          </button>
        )}
      </header>

      <div ref={scrollRef} className="flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          <EmptyState hasDocuments={hasDocuments} onUpload={onOpenPicker} />
        ) : (
          <div className="mx-auto flex max-w-3xl flex-col gap-6 p-6">
            {messages.map((message) => (
              <ChatMessage key={message.id} message={message} />
            ))}
          </div>
        )}
      </div>

      <ChatInput
        onSubmit={onSubmit}
        onStop={onStop}
        disabled={!hasDocuments}
        streaming={streaming}
      />
    </div>
  );
}