import type { HTMLAttributes } from "react";
import { cn } from "../../lib/cn";

/** The rounded white block every landing section sits in. */
export function Panel({ className, ...props }: HTMLAttributes<HTMLElement>) {
  return <section className={cn("rounded-[28px] bg-surface", className)} {...props} />;
}
