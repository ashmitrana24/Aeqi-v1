import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AeqiLogo, AeqiMark } from "@/components/landing/Icons";

describe("Aeqi brand marks", () => {
  it("lockup is one labelled image, so links that wrap it get an accessible name", () => {
    render(<AeqiLogo title="Aeqi home" />);
    expect(screen.getByRole("img", { name: "Aeqi home" })).toBeInTheDocument();
  });

  it("only the animated lockup gets the draw-in classes", () => {
    const { container, rerender } = render(<AeqiLogo />);
    expect(container.querySelector(".aeqi-logo-animated")).toBeNull();
    rerender(<AeqiLogo animated />);
    expect(container.querySelector(".aeqi-logo-animated .aeqi-word")).not.toBeNull();
  });

  it("standalone mark is decorative and follows currentColor", () => {
    const { container } = render(<AeqiMark />);
    const svg = container.querySelector("svg")!;
    expect(svg).toHaveAttribute("aria-hidden", "true");
    expect(container.innerHTML).toContain('fill="currentColor"');
  });
});

describe("decorative lockup", () => {
  it("is hidden from assistive tech so a labelled link is not named twice", () => {
    const { container } = render(<AeqiLogo decorative />);
    expect(screen.queryByRole("img")).toBeNull();
    expect(container.querySelector("svg")).toHaveAttribute("aria-hidden", "true");
  });
});
