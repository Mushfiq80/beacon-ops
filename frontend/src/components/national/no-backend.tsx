"use client";

import { Radio } from "lucide-react";
import { API_URL, useMode } from "@/lib/live";

/** Shown in Drill mode (or with no backend) for pages that only exist on live data. */
export function NoBackend({ what }: { what: string }) {
  const setMode = useMode((s) => s.setMode);
  return (
    <div className="grid min-h-[60vh] place-items-center p-6">
      <div className="max-w-md rounded-2xl border bg-card p-6 text-center shadow-sm">
        <Radio className="mx-auto size-8 text-primary" />
        <h2 className="font-display mt-3 text-lg font-bold">{what} runs on live data</h2>
        <p className="text-muted-foreground mt-1 text-sm">
          {API_URL ? "You are in Drill mode, which only has the KESTREL exercise. Switch to Live to see every district." : "This deployment has no backend configured yet (NEXT_PUBLIC_API_URL)."}
        </p>
        {API_URL && <button onClick={() => setMode("live")} className="mt-4 rounded-md bg-emerald-600 px-4 py-2 text-sm font-semibold text-white">Switch to Live</button>}
      </div>
    </div>
  );
}
