"use client";

import React, { useEffect, useState } from "react";
import { markLocaleHydrated } from "@/lib/i18n";

export function LocaleHydrator({ children }: { children: React.ReactNode }) {
  const [tick, setTick] = useState(0);
  useEffect(() => {
    markLocaleHydrated();
    setTick((t) => t + 1);
  }, []);
  return <div data-loc-ready={tick}>{children}</div>;
}
