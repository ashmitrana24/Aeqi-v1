import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createRef } from "react";
import { describe, expect, it, vi } from "vitest";
import { EmptyState, Frame, Kicker, StatGrid, StatTile, TactileButton, tactileButtonClasses } from "@/components/ui";

describe("TactileButton", () => {
  it("defaults to type=button so it never submits a form by accident", () => {
    render(<TactileButton>Upload</TactileButton>);
    expect(screen.getByRole("button", { name: "Upload" })).toHaveAttribute("type", "button");
  });

  it("forwards clicks, refs and disabled state", async () => {
    const onClick = vi.fn();
    const ref = createRef<HTMLButtonElement>();
    const { rerender } = render(
      <TactileButton ref={ref} onClick={onClick}>
        Go
      </TactileButton>,
    );
    await userEvent.click(screen.getByRole("button"));
    expect(onClick).toHaveBeenCalledTimes(1);
    expect(ref.current).toBeInstanceOf(HTMLButtonElement);

    rerender(
      <TactileButton onClick={onClick} disabled>
        Go
      </TactileButton>,
    );
    await userEvent.click(screen.getByRole("button"));
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("lets a caller class override a default one", () => {
    const cls = tactileButtonClasses("secondary", "sm", "h-12");
    expect(cls).toContain("h-12");
    expect(cls).not.toContain("h-8");
  });

  it("has a visible keyboard focus style", () => {
    expect(tactileButtonClasses()).toContain("focus-visible:outline-[var(--accent)]");
  });
});

describe("Frame", () => {
  it("renders kicker, actions and body, with decorative dots hidden from assistive tech", () => {
    const { container } = render(
      <Frame kicker="Documents" actions={<button>New</button>} aria-label="Documents panel">
        <p>body</p>
      </Frame>,
    );
    const region = screen.getByRole("region", { name: "Documents panel" });
    expect(region).toHaveTextContent("Documents");
    expect(screen.getByRole("button", { name: "New" })).toBeInTheDocument();
    expect(screen.getByText("body")).toBeInTheDocument();
    expect(container.querySelectorAll('[aria-hidden="true"]')).toHaveLength(4);
  });

  it("can drop the dots, header and padding", () => {
    const { container } = render(
      <Frame as="div" dots={false} flush>
        <table />
      </Frame>,
    );
    expect(container.querySelectorAll('[aria-hidden="true"]')).toHaveLength(0);
    expect(container.querySelector(".p-6")).toBeNull();
  });
});

describe("Kicker, StatTile, EmptyState", () => {
  it("Kicker renders mono caps text", () => {
    render(<Kicker>Risk score</Kicker>);
    expect(screen.getByText("Risk score").className).toMatch(/font-mono.*uppercase/);
  });

  it("StatTile shows label, value and hint", () => {
    render(
      <StatGrid>
        <StatTile label="Findings" value={12} hint="3 high" />
      </StatGrid>,
    );
    expect(screen.getByText("Findings")).toBeInTheDocument();
    expect(screen.getByText("12")).toBeInTheDocument();
    expect(screen.getByText("3 high")).toBeInTheDocument();
  });

  it("EmptyState shows title, description and action", () => {
    render(
      <EmptyState
        title="No documents yet"
        description="Upload a PDF to start."
        action={<TactileButton>Upload</TactileButton>}
      />,
    );
    expect(screen.getByRole("heading", { name: "No documents yet" })).toBeInTheDocument();
    expect(screen.getByText("Upload a PDF to start.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Upload" })).toBeInTheDocument();
  });
});
