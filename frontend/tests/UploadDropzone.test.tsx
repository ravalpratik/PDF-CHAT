import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { UploadDropzone } from "@/components/UploadDropzone";

function dropFiles(element: HTMLElement, files: File[]) {
  fireEvent.drop(element, { dataTransfer: { files } });
}

const pdf = (name: string, size = 10) =>
  new File([new ArrayBuffer(size)], name, { type: "application/pdf" });

describe("UploadDropzone", () => {
  it("accepts a PDF drop and calls onFiles", () => {
    const onFiles = vi.fn();
    render(<UploadDropzone onFiles={onFiles} uploading={false} progress={null} />);

    const dropzone = screen.getByRole("button", { name: /upload pdf files/i });
    dropFiles(dropzone, [pdf("paper.pdf")]);

    expect(onFiles).toHaveBeenCalledTimes(1);
    expect(onFiles.mock.calls[0][0][0].name).toBe("paper.pdf");
  });

  it("rejects non-PDF files with an error", () => {
    const onFiles = vi.fn();
    render(<UploadDropzone onFiles={onFiles} uploading={false} progress={null} />);

    const dropzone = screen.getByRole("button", { name: /upload pdf files/i });
    dropFiles(dropzone, [new File(["text"], "notes.txt", { type: "text/plain" })]);

    expect(onFiles).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Only PDF files are allowed.",
    );
  });

  it("rejects oversized files with an error", () => {
    const onFiles = vi.fn();
    render(<UploadDropzone onFiles={onFiles} uploading={false} progress={null} />);

    const dropzone = screen.getByRole("button", { name: /upload pdf files/i });
    dropFiles(dropzone, [pdf("big.pdf", 51 * 1024 * 1024)]);

    expect(onFiles).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent(
      "exceeds the 50 MB limit",
    );
  });
});