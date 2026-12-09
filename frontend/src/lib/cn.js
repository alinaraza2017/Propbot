import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

/**
 * Merges Tailwind class names, letting later classes override earlier ones (shadcn/ui convention).
 * @param {...unknown} inputs class names, arrays or condition objects
 * @returns {string} the merged class string
 */
export function cn(...inputs) {
  return twMerge(clsx(inputs));
}
