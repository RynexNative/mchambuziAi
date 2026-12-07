/** Ids of landing sections that the navigation links to. */
export const sectionIds = {
  main: "main",
  howItWorks: "how-it-works",
  coverage: "coverage",
  principles: "principles",
  demo: "demo",
} as const;

export function anchor(id: string): string {
  return `#${id}`;
}
