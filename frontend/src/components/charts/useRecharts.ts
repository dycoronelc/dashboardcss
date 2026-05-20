import { useEffect, useState } from "react";

export type RechartsModule = typeof import("recharts");

let cached: RechartsModule | null = null;
let loadPromise: Promise<RechartsModule> | null = null;

export function loadRecharts(): Promise<RechartsModule> {
  if (cached) return Promise.resolve(cached);
  if (!loadPromise) {
    loadPromise = import("recharts").then((module) => {
      cached = module;
      return module;
    });
  }
  return loadPromise;
}

export function useRecharts(): RechartsModule | null {
  const [module, setModule] = useState<RechartsModule | null>(cached);

  useEffect(() => {
    if (module) return;
    loadRecharts().then(setModule);
  }, [module]);

  return module;
}
