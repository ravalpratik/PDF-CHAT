"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Sidebar, type SidebarHandle } from "@/components/Sidebar";
import { ChatWindow } from "@/components/ChatWindow";
import { useChat } from "@/hooks/useChat";
import { useDocuments } from "@/hooks/useDocuments";

export default function ChatPage() {
  const [selectedDocumentId, setSelectedDocumentId] = useState<string | null>(
    null,
  );
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const sidebarRef = useRef<SidebarHandle>(null);

  const {
    documents,
    isLoading,
    isError,
    upload,
    uploadStatus,
    remove,
  } = useDocuments();

  const { messages, streaming, sendMessage, stopStreaming, clearHistory } =
    useChat(selectedDocumentId);

  const handleUploadFiles = useCallback(
    (files: File[]) => {
      for (const file of files) {
        upload({ file, onProgress: setUploadProgress });
      }
    },
    [upload],
  );

  const handleOpenPicker = useCallback(() => {
    sidebarRef.current?.openPicker();
  }, []);

  const handleSelectDocument = useCallback((documentId: string | null) => {
    setSelectedDocumentId(documentId);
  }, []);

  useEffect(() => {
    if (uploadStatus.isIdle) setUploadProgress(null);
  }, [uploadStatus.isIdle, uploadStatus.isPending]);

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar
        ref={sidebarRef}
        documents={documents}
        selectedDocumentId={selectedDocumentId}
        documentsLoading={isLoading}
        documentsError={isError}
        uploading={uploadStatus.isPending}
        uploadProgress={uploadProgress}
        onSelectDocument={handleSelectDocument}
        onDeleteDocument={(id) => remove(id)}
        onUploadFiles={handleUploadFiles}
      />
      <ChatWindow
        messages={messages}
        streaming={streaming}
        selectedDocumentId={selectedDocumentId}
        hasDocuments={documents.length > 0}
        onSubmit={(question) => {
          void sendMessage(question);
        }}
        onStop={stopStreaming}
        onClear={clearHistory}
        onOpenPicker={handleOpenPicker}
      />
    </div>
  );
}