import { AlertCircle } from "lucide-react";

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="flex items-center gap-2 rounded-lg border border-ps-red/30 bg-red-50 px-4 py-3 text-sm text-ps-red"
    >
      <AlertCircle size={18} />
      <span>{message}</span>
    </div>
  );
}
