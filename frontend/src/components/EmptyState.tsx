import { Inbox } from "lucide-react";

export function EmptyState({ title, description }: { title: string; description?: string }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-ps-blue/20 bg-white py-12 text-center">
      <Inbox className="mb-3 text-ps-teal" size={36} />
      <p className="font-medium text-ps-navy">{title}</p>
      {description && <p className="mt-1 max-w-sm text-sm text-ps-gray700/70">{description}</p>}
    </div>
  );
}
