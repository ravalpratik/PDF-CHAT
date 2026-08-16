import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { SourceCitationCard } from "@/components/SourceCitation";
import type { SourceCitation } from "@/types";

const source: SourceCitation = {
  document_id: "doc-12345678",
  filename: "transformers.pdf",
  page: 8,
  chunk_id: "abcdef12345678",
  snippet: "The attention mechanism allows models to focus on relevant parts.",
};

describe("SourceCitationCard", () => {
  it("renders filename and page", () => {
    render(<SourceCitationCard source={source} />);
    expect(screen.getByText("transformers.pdf")).toBeInTheDocument();
    expect(screen.getByText("page 8")).toBeInTheDocument();
  });

  it("expands to show the snippet", async () => {
    render(<SourceCitationCard source={source} />);
    expect(
      screen.queryByText(/allows models to focus/),
    ).not.toBeInTheDocument();

    await userEvent.click(
      screen.getByRole("button", { name: /transformers\.pdf/i }),
    );
    expect(
      screen.getByText(/allows models to focus on relevant parts/),
    ).toBeInTheDocument();
    expect(screen.getByText(/chunk abcdef12/i)).toBeInTheDocument();
  });
});