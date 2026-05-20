import { cn } from "@/lib/utils";
import { forwardRef, type SelectHTMLAttributes } from "react";

export const Select = forwardRef<HTMLSelectElement, SelectHTMLAttributes<HTMLSelectElement>>(
  function Select({ className, children, ...props }, ref) {
    return (
      <select
        ref={ref}
        className={cn(
          "w-full rounded-lg border border-ps-blue/20 bg-white px-3 py-2 text-sm outline-none transition focus:border-ps-teal focus:ring-2 focus:ring-ps-teal/20",
          className,
        )}
        {...props}
      >
        {children}
      </select>
    );
  },
);
