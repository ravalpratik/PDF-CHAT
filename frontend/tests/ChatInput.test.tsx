import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ChatInput } from "@/components/ChatInput";

function setup(props: Partial<React.ComponentProps<typeof ChatInput>> = {}) {
  const onSubmit = vi.fn();
  const onStop = vi.fn();
  render(
    <ChatInput
      onSubmit={onSubmit}
      onStop={onStop}
      disabled={false}
      streaming={false}
      {...props}
    />,
  );
  return { onSubmit, onStop };
}

describe("ChatInput", () => {
  it("submits the question with Enter", async () => {
    const { onSubmit } = setup();
    const textarea = screen.getByLabelText("Ask a question");
    await userEvent.type(textarea, "What is attention?");
    await userEvent.keyboard("{Enter}");
    expect(onSubmit).toHaveBeenCalledWith("What is attention?");
    expect(textarea).toHaveValue("");
  });

  it("does not submit while streaming", async () => {
    const { onSubmit } = setup({ streaming: true });
    const textarea = screen.getByLabelText("Ask a question");
    await userEvent.type(textarea, "Hello");
    await userEvent.keyboard("{Enter}");
    expect(onSubmit).not.toHaveBeenCalled();
    expect(screen.getByLabelText("Stop generating")).toBeInTheDocument();
  });

  it("does not submit an empty message", async () => {
    const { onSubmit } = setup();
    await userEvent.keyboard("{Enter}");
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("stops generation via the stop button", async () => {
    const { onStop } = setup({ streaming: true });
    await userEvent.click(screen.getByLabelText("Stop generating"));
    expect(onStop).toHaveBeenCalled();
  });

  it("is disabled when disabled is true", () => {
    setup({ disabled: true });
    expect(screen.getByLabelText("Ask a question")).toBeDisabled();
  });
});