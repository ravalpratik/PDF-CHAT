"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { DocumentInfo } from "@/types";

const DOCUMENTS_KEY = ["documents"] as const;

export function useDocuments() {
  const queryClient = useQueryClient();

  const {
    data: documents = [],
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: DOCUMENTS_KEY,
    queryFn: api.listDocuments,
    refetchInterval: (query) => {
      const docs = query.state.data as DocumentInfo[] | undefined;
      return docs?.some((doc) => doc.status === "processing") ? 2000 : false;
    },
  });

  const uploadMutation = useMutation({
    mutationFn: ({
      file,
      onProgress,
    }: {
      file: File;
      onProgress?: (percent: number) => void;
    }) => api.uploadDocument(file, onProgress),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: DOCUMENTS_KEY });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (documentId: string) => api.deleteDocument(documentId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: DOCUMENTS_KEY });
    },
  });

  return {
    documents,
    isLoading,
    isError,
    error,
    refetch,
    upload: uploadMutation.mutate,
    uploadStatus: uploadMutation,
    remove: deleteMutation.mutate,
    deleteStatus: deleteMutation,
  };
}