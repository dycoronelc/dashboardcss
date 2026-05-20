import { Suspense, type ReactNode } from "react";
import { LoadingSkeleton } from "@/components/LoadingSkeleton";

type Props = {
  children: ReactNode;
  fallbackClassName?: string;
};

export function ChartSuspense({
  children,
  fallbackClassName = "h-72 w-full",
}: Props) {
  return (
    <Suspense fallback={<LoadingSkeleton className={fallbackClassName} />}>
      {children}
    </Suspense>
  );
}
