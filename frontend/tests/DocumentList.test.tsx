import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { DocumentList } from "@/components/DocumentList";
import type { DocumentInfo } from "@/types";

const documents: DocumentInfo[] = [
  {
    id: "doc-1",
    filename: "paper.pdf",
    page_count: 15,
    chunk_count: 60,
    status: "processed",
    error: null,
    size_bytes: 2048,
    created_at: "2026-01-01T00:00:00Z",
  },
  {
    id: "doc-2",
    filename: "report.pdf",
    page_count: null,
    chunk_count: null,
    status: "processing",
    error: null,
    size_bytes: 4096,
    created_at: "2026-01-02T00:00:00Z",
  },
];

describe("DocumentList", () => {
  it("renders processed documents with metadata", () => {
    render(
      <DocumentList
        documents={documents}
        selectedDocumentId={null}
        isLoading={false}
        isError={false}
        onSelect={() => {}}
        onDelete={() => {}}
      />,
    );
    expect(screen.getByText("paper.pdf")).toBeInTheDocument();
    expect(screen.getByText(/15 pages/)).toBeInTheDocument();
  });

  it("shows a processing indicator", () => {
    render(
      <DocumentList
        documents={documents}
        selectedDocumentId={null}
        isLoading={false}
        isError={false}
        onSelect={() => {}}
        onDelete={() => {}}
      />,
    );
    expect(screen.getByText("report.pdf")).toBeInTheDocument();
    expect(screen.getByText("Processing uploads…")).toBeInTheDocument();
  });

  it("selecting a document calls onSelect", async () => {
    const onSelect = vi.fn();
    render(
      <DocumentList
        documents={[documents[0]]}
        selectedDocumentId={null}
        isLoading={false}
        isError={false}
        onSelect={onSelect}
        onDelete={() => {}}
      />,
    );
    await userEvent.click(screen.getByText("paper.pdf"));
    expect(onSelect).toHaveBeenCalledWith("doc-1");
  });

  it("deleting a document calls onDelete", async () => {
    const onDelete = vi.fn();
    render(
      <DocumentList
        documents={[documents[0]]}
        selectedDocumentId={null}
        isLoading={false}
        isError={false}
        onSelect={() => {}}
        onDelete={onDelete}
      />,
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Delete paper.pdf" }),
    );
    expect(onDelete).toHaveBeenCalledWith("doc-1");
  });

  it("selecting 'All documents' clears the selection", async () => {
    const onSelect = vi.fn();
    render(
      <DocumentList
        documents={[documents[0]]}
        selectedDocumentId="doc-1"
        isLoading={false}
        isError={false}
        onSelect={onSelect}
        onDelete={() => {}}
      />,
    );
    await userEvent.click(screen.getByText("All documents"));
    expect(onSelect).toHaveBeenCalledWith(null);
  });
});