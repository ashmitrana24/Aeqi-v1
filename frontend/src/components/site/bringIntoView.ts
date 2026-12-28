/** On narrow screens the details sit below the list, so move to them after a tap. */
export function bringIntoView(id: string) {
  if (!window.matchMedia?.("(max-width: 1023px)").matches) return;
  const smooth = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.getElementById(id)?.scrollIntoView({ behavior: smooth ? "smooth" : "auto", block: "center" });
}
