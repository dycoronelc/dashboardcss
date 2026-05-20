import { cn } from "@/lib/utils";
import type { LucideIcon } from "lucide-react";

type Props = {
  title: string;
  value: string;
  subtitle?: string;
  icon?: LucideIcon;
  accent?: "navy" | "teal" | "gold" | "red";
};

const accents = {
  navy: "text-ps-navy bg-ps-aqua",
  teal: "text-ps-teal bg-ps-aqua",
  gold: "text-ps-gold bg-amber-50",
  red: "text-ps-red bg-red-50",
};

export function KpiCard({ title, value, subtitle, icon: Icon, accent = "navy" }: Props) {
  return (
    <div className="rounded-xl border border-ps-blue/10 bg-white p-5 shadow-card">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-ps-gray700/70">
            {title}
          </p>
          <p className="mt-2 text-2xl font-semibold text-ps-navy">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-ps-gray700/60">{subtitle}</p>}
        </div>
        {Icon && (
          <div className={cn("rounded-lg p-2.5", accents[accent])}>
            <Icon size={22} />
          </div>
        )}
      </div>
    </div>
  );
}
