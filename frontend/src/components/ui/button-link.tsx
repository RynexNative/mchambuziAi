import type { AnchorHTMLAttributes } from "react";
import { cn } from "../../lib/cn";
import { buttonClasses, type ButtonSize, type ButtonVariant } from "./button-styles";

interface ButtonLinkProps extends AnchorHTMLAttributes<HTMLAnchorElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
}

/** A link styled as a button: navigation stays an `<a>` for accessibility. */
export function ButtonLink({ variant = "primary", size, className, ...props }: ButtonLinkProps) {
  return <a className={cn(buttonClasses(variant, size), className)} {...props} />;
}
