/** Product naming in one place: the project name may still change. */
export const brand = {
  name: "Mchambuzi",
  suffix: "AI",
} as const;

export const brandFullName = `${brand.name} ${brand.suffix}`;
