import type { ReactNode } from "react";

type Props = {
  title: string;
  description?: string;
  children: ReactNode;
  className?: string;
};

export function ChartCard({ title, description, children, className }: Props) {
  return (
    <div
      className={`rounded-xl border border-ps-blue/10 bg-white p-5 shadow-card ${className ?? ""}`}
    >
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-ps-navy">{title}</h3>
        {description && (
          <p className="mt-0.5 text-xs text-ps-gray700/60">{description}</p>
        )}
      </div>
      {children}
    </div>
  );
}
