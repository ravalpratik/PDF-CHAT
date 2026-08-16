"use client";

import { AlertTriangle, Bot, User } from "lucide-react";
import type { ChatMessage as ChatMessageType } from "@/types";
import { Markdown } from "@/components/Markdown";
import { SourceCitationCard } from "@/components/SourceCitation";

interface ChatMessageProps {
  message: ChatMessageType;
}

export function ChatMessage({ message }: ChatMessageProps) {
  const isUser = message.role === "user";

  return (
    <div
      className={`flex gap-3 ${isUser ? "flex-row-reverse" : ""}`}
      role={message.error ? "alert" : undefined}
    >
      <div
        className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
          isUser
            ? "bg-brand-600 text-white"
            : "bg-gray-200 text-gray-600 dark:bg-gray-700 dark:text-gray-200"
        }`}
        aria-hidden
      >
        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>

      <div
        className={`max-w-[80%] space-y-2 ${
          isUser ? "items-end" : "items-start"
        }`}
      >
        <div
          className={`animate-fade-in rounded-2xl px-4 py-3 text-sm leading-relaxed ${
            isUser
              ? "bg-brand-600 text-white"
              : message.error
                ? "border border-red-200 bg-red-50 text-red-800 dark:border-red-900 dark:bg-red-950/50 dark:text-red-300"
                : "bg-white text-gray-800 shadow-sm ring-1 ring-gray-200 dark:bg-gray-800 dark:text-gray-100 dark:ring-gray-700"
          }`}
        >
          {isUser ? (
            <p>{message.content}</p>
          ) : message.error ? (
            <p className="flex items-start gap-2">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
              {message.content}
            </p>
          ) : (
            <div className={message.streaming && !message.content ? "min-h-4" : ""}>
              <Markdown content={message.content} />
              {message.streaming && (
                <span
                  className="ml-0.5 inline-block h-4 w-2 animate-pulse rounded-sm bg-brand-500 align-middle"
                  aria-label="Assistant is typing"
                />
              )}
            </div>
          )}
        </div>

        {!isUser && message.sources && message.sources.length > 0 && (
          <div className="space-y-1.5" aria-label="Sources">
            <p className="text-[11px] font-medium uppercase tracking-wide text-gray-400 dark:text-gray-500">
              Sources
            </p>
            {message.sources.map((source) => (
              <SourceCitationCard key={source.chunk_id} source={source} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}