"use client";

import React from "react";

export function DashboardSkeleton() {
  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div className="h-10 w-64 rounded-xl skeleton-shimmer" />
        <div className="h-9 w-56 rounded-xl skeleton-shimmer" />
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="h-28 rounded-2xl border border-border skeleton-shimmer" />
        ))}
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 h-72 rounded-2xl border border-border skeleton-shimmer" />
        <div className="h-72 rounded-2xl border border-border skeleton-shimmer" />
      </div>
      <div className="h-64 rounded-2xl border border-border skeleton-shimmer" />
    </div>
  );
}

export function TableSkeleton() {
  return (
    <div className="space-y-4">
      <div className="h-10 w-64 rounded-xl skeleton-shimmer" />
      <div className="rounded-2xl border border-border bg-card p-4 space-y-3">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="h-9 rounded-lg skeleton-shimmer" />
        ))}
      </div>
    </div>
  );
}
