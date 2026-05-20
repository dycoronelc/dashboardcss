import { LoadingSkeleton } from "@/components/LoadingSkeleton";

export function ChartsLoadingPlaceholder() {
  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-2">
        <LoadingSkeleton className="h-72 w-full" />
        <LoadingSkeleton className="h-72 w-full" />
      </div>
      <LoadingSkeleton className="h-72 w-full" />
    </div>
  );
}
