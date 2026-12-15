"use client";

/* Live data layer: talks to the Beacon Ops FastAPI backend (NEXT_PUBLIC_API_URL).
   The "drill" mode keeps the synthetic Exercise Cyclone KESTREL scenario for training and demos. */

import { useCallback, useEffect, useRef, useState } from "react";
import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");
export const hasApi = () => Boolean(API_URL);

type Mode = "live" | "drill";
type ModeState = { mode: Mode; officer: string; setMode: (m: Mode) => void; setOfficer: (n: string) => void };

export const useMode = create<ModeState>()(
  persist(
    (set) => ({
      mode: API_URL ? "live" : "drill",
      officer: "",
      setMode: (mode) => set({ mode }),
      setOfficer: (officer) => set({ officer }),
    }),
    { name: "beacon.mode", storage: createJSONStorage(() => localStorage), version: 1 }
  )
);

export class ApiError extends Error {}

export async function apiGet<T>(path: string): Promise<T> {
  if (!API_URL) throw new ApiError("Backend not configured (NEXT_PUBLIC_API_URL).");
  const r = await fetch(`${API_URL}${path}`, { cache: "no-store" });
  if (!r.ok) throw new ApiError(`${r.status} ${await r.text().catch(() => "")}`.slice(0, 300));
  return r.json() as Promise<T>;
}

export async function apiPost<T>(path: string, body: unknown, headers: Record<string, string> = {}): Promise<T> {
  if (!API_URL) throw new ApiError("Backend not configured (NEXT_PUBLIC_API_URL).");
  const r = await fetch(`${API_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(body),
  });
  const txt = await r.text();
  if (!r.ok) {
    let msg = txt;
    try {
      msg = JSON.parse(txt).detail ?? txt;
    } catch {}
    throw new ApiError(typeof msg === "string" ? msg : JSON.stringify(msg));
  }
  return (txt ? JSON.parse(txt) : null) as T;
}

/** Fetch + poll a GET endpoint. `refreshMs` = 0 disables polling. */
export function useApi<T>(path: string | null, refreshMs = 60_000) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(Boolean(path));
  const alive = useRef(true);

  const load = useCallback(async () => {
    if (!path) return;
    try {
      const d = await apiGet<T>(path);
      if (alive.current) {
        setData(d);
        setError(null);
      }
    } catch (e) {
      if (alive.current) setError((e as Error).message);
    } finally {
      if (alive.current) setLoading(false);
    }
  }, [path]);

  useEffect(() => {
    alive.current = true;
    const first = setTimeout(load, 0);
    const t = refreshMs ? setInterval(load, refreshMs) : undefined;
    return () => {
      alive.current = false;
      clearTimeout(first);
      if (t) clearInterval(t);
    };
  }, [load, refreshMs]);

  return { data, error, loading, reload: load };
}

/* ---------------- API types (mirror the backend) ---------------- */

export type LiveHazard = "cyclone" | "flood" | "heatwave" | "landslide" | "coldwave" | "earthquake" | "wildfire" | "storm" | "drought" | "volcano" | "other";

export type LiveEvent = {
  id: string;
  source: string;
  name: string;
  hazard: LiveHazard;
  is_simulation: boolean;
  status: "watch" | "warning" | "active" | "recovery" | "closed";
  severity: number;
  alert_level: string | null;
  country: string | null;
  lat: number | null;
  lon: number | null;
  in_roi: boolean;
  distance_km: number | null;
  magnitude: number | null;
  magnitude_unit: string | null;
  track: [number, number, string?][];
  url: string | null;
  summary: string | null;
  started_at: string | null;
  updated_at: string;
};

export type Overview = {
  country: string;
  events: LiveEvent[];
  counts: Record<string, number | string | null>;
};

export type LiveTask = {
  id: string;
  event_id: string;
  site_id: string;
  site_name: string;
  district: string;
  title: string;
  message_en: string;
  message_bn: string;
  channel: string;
  sop_clause: string;
  reasoning: string;
  status: "draft" | "pending_approval" | "sent" | "rejected" | "done";
  approved_by: string | null;
  approved_at: string | null;
  due_at: string | null;
  created_at: string;
};

export type LiveReport = {
  id: string;
  event_id: string | null;
  channel: string;
  reporter: string | null;
  text_original: string;
  lat: number | null;
  lon: number | null;
  district: string | null;
  checks: Record<string, string>;
  hazard: string | null;
  verdict: "pending" | "verified" | "unsure" | "rejected";
  confidence: number | null;
  ai_note: string | null;
  reviewed_by: string | null;
  received_at: string;
};

export type IntelFact = { metric: string; low: number; high: number; value: number | null; area: string | null; quote: string; method: string };
export type LiveIntel = {
  id: string;
  source_type: string;
  source_name: string;
  url: string;
  title: string;
  summary: string;
  lang: string;
  hazard: string | null;
  districts: string[];
  event_id: string | null;
  credibility: number;
  facts: IntelFact[];
  published_at: string | null;
  fetched_at: string;
};

export type ClaimSource = { value: number; quote: string; weight: number; source_name: string; source_type: string; url: string; published_at: string | null };
export type LiveClaim = {
  id: string;
  topic: string;
  event_id: string | null;
  metric: string;
  area: string;
  value: number | null;
  value_low: number | null;
  value_high: number | null;
  status: "ai_verified" | "conflict" | "needs_review" | "unsure" | "human_confirmed" | "rejected";
  agreement: number | null;
  n_sources: number;
  analysis: string;
  confirmed_by: string | null;
  confirmed_value: number | null;
  lat: number | null;
  lon: number | null;
  sources: ClaimSource[];
};

export type LiveForecast = {
  id: string;
  event_id: string;
  event_name: string;
  is_simulation: boolean;
  district: string;
  lat: number;
  lon: number;
  exposed_people: number;
  displaced_low: number;
  displaced_expected: number;
  displaced_high: number;
  houses_low: number;
  houses_expected: number;
  houses_high: number;
  confidence: number;
  model_version: string;
};

export type LiveAllocation = { id: string; event_id: string; resource: string; district: string; quantity: number; reasoning: string; status: string; approved_by: string | null };

export type LiveAgent = {
  id: string;
  name: string;
  phase: string;
  every_min: number | null;
  tools: string[];
  description: string;
  runs_24h?: number;
  last_run?: string;
  last_status?: string;
  last_summary?: string;
  avg_seconds?: number;
};

export type LiveRun = { id: string; agent_id: string; trigger: string; status: string; summary: string; items: number; tool_calls: string[]; model: string; started_at: string; finished_at: string | null };
export type SourceStatus = { source_id: string; last_ok: string | null; last_error: string | null; last_error_at: string | null; last_count: number | null };
export type Outlook = { location: string; date: string; tmax: number; tmin: number; precip_mm: number; wind_kmh: number; flags: string[] };

/* ---------------- helpers ---------------- */

export const HZ_VAR: Record<string, string> = {
  cyclone: "--hz-surge",
  flood: "--hz-flood",
  earthquake: "--hz-quake",
  heatwave: "--hz-heat",
  coldwave: "--hz-cold",
  landslide: "--hz-landslide",
  wildfire: "--hz-fire",
  storm: "--hz-lightning",
  drought: "--hz-erosion",
  volcano: "--hz-fire",
  other: "--hz-road",
};

export const HZ_BN: Record<string, string> = {
  cyclone: "ঘূর্ণিঝড়",
  flood: "বন্যা",
  earthquake: "ভূমিকম্প",
  heatwave: "তাপপ্রবাহ",
  coldwave: "শৈত্যপ্রবাহ",
  landslide: "ভূমিধস",
  wildfire: "দাবানল",
  storm: "ঝড়",
  drought: "খরা",
  volcano: "আগ্নেয়গিরি",
};

export const METRIC_LABEL: Record<string, string> = {
  deaths: "Deaths",
  injured: "Injured",
  missing: "Missing",
  displaced: "Displaced",
  in_shelters: "In shelters",
  stranded: "Stranded",
  houses_damaged: "Houses damaged",
};

export function ago(iso?: string | null) {
  if (!iso) return "—";
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  return `${Math.round(s / 86400)} d ago`;
}

export const nf = (n: number | null | undefined) => (n == null ? "—" : Math.round(n).toLocaleString("en-US"));
export const range = (lo?: number | null, hi?: number | null) => (lo == null ? "—" : lo === hi || hi == null ? nf(lo) : `${nf(lo)}–${nf(hi)}`);
