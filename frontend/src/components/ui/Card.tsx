import { cn } from "@/lib/utils";
import type { HTMLAttributes, ReactNode } from "react";

export function Card({
  className,
  children,
  ...props
}: HTMLAttributes<HTMLDivElement> & { children: ReactNode }) {
  return (
    <div
      className={cn("rounded-xl border border-ps-blue/10 bg-white p-5 shadow-card", className)}
      {...props}
    >
      {children}
    </div>
  );
}
