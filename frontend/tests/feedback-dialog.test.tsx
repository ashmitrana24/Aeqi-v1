import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({ usePathname: () => "/app/documents/abc" }));
const sendFeedback = vi.fn().mockResolvedValue({ message: "Thanks, your feedback was sent." });
vi.mock("@/lib/api", () => ({ api: { sendFeedback: (...a: unknown[]) => sendFeedback(...a) } }));

import { FeedbackDialog } from "@/components/feedback-dialog";

function Harness() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}>Send feedback</button>
      <FeedbackDialog open={open} onOpenChange={setOpen} />
    </>
  );
}

describe("FeedbackDialog", () => {
  it("sends the trimmed message with the current page and confirms inside the dialog", async () => {
    render(<Harness />);
    fireEvent.click(screen.getByRole("button", { name: "Send feedback" }));
    fireEvent.change(screen.getByLabelText("Message"), { target: { value: "  Clause list is great  " } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Thanks, your feedback was sent."));
    expect(sendFeedback).toHaveBeenCalledWith("Clause list is great", "/app/documents/abc");
    expect(screen.getByLabelText("Message")).toHaveValue("");
  });

  it("does not send an empty message", () => {
    sendFeedback.mockClear();
    render(<Harness />);
    fireEvent.click(screen.getByRole("button", { name: "Send feedback" }));
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Please write a message first.");
    expect(sendFeedback).not.toHaveBeenCalled();
  });
});
