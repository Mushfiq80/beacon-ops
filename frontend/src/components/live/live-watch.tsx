"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useMemo, useState } from "react";
import { Activity, Bot, CheckCircle2, Clock, ExternalLink, Globe2, MapPin, Newspaper, Satellite, ThermometerSun, Users, XCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import { ago, nf, useApi, type LiveEvent, type LiveForecast, type LiveRun, type Outlook, type Overview, type SourceStatus } from "@/lib/live";
import { useBeacon } from "@/lib/store";
import { HazardChip, LiveHero, SeverityDots, State, StatTile, StatusPill } from "@/components/live/kit";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

const LiveMap = dynamic(() => import("@/components/live/live-map"), { ssr: false, loading: () => <div className="bg-muted h-[460px] animate-pulse rounded-xl" /> });

const SOURCE_LABEL: Record<string, string> = {
  gdacs: "GDACS", usgs: "USGS", eonet: "NASA EONET", openmeteo: "Open-Meteo", dailystar_env: "Daily Star · Env",
  dailystar_bd: "Daily Star · BD", prothomalo: "Prothom Alo", un_news_ap: "UN News", gdelt: "GDELT", reliefweb: "ReliefWeb",
  youtube: "YouTube", windy: "Windy Webcams",
};

export function LiveWatch() {
  const lang = useBeacon((s) => s.lang);
  const [scope, setScope] = useState<"country" | "region" | "world">("region");
  const ov = useApi<Overview>("/v1/overview", 60_000);
  const all = useApi<LiveEvent[]>(scope === "world" ? "/v1/events?scope=global&limit=400" : "/v1/events?scope=country", 120_000);
  const fc = useApi<LiveForecast[]>("/v1/forecasts", 300_000);
  const runs = useApi<LiveRun[]>("/v1/agents/runs?limit=12", 60_000);
  const src = useApi<SourceStatus[]>("/v1/sources", 120_000);
  const out = useApi<Outlook[]>("/v1/outlook", 600_000);
  const c = ov.data?.counts ?? {};

  const realEvents = (ov.data?.events ?? []).filter((e) => !e.is_simulation);
  const fcReal = useMemo(() => (fc.data ?? []).filter((f) => !f.is_simulation), [fc.data]);
  const fcShown = fcReal.length ? fcReal : fc.data ?? [];

  const worldStats = useMemo(() => {
    const m: Record<string, number> = {};
    for (const e of all.data ?? []) m[e.hazard] = (m[e.hazard] ?? 0) + 1;
    return Object.entries(m).sort((a, b) => b[1] - a[1]);
  }, [all.data]);

  return (
    <div className="flex flex-col gap-5 p-4 md:p-6">
      <LiveHero
        kicker={`Live · ${ov.data?.country ?? "Bangladesh"} · updated ${ago(String(c.last_agent_run ?? ""))}`}
        title={lang === "bn" ? "লাইভ পর্যবেক্ষণ: এই মুহূর্তে কী ঘটছে" : "Live Watch: what is happening right now"}
        subtitle="Real feeds from GDACS, USGS, NASA EONET, Open-Meteo and national news, read by 13 AI agents. Nothing is sent or published without a named officer."
        right={
          <div className="flex items-center gap-1 rounded-full border bg-card/70 p-0.5 text-xs font-semibold backdrop-blur">
            {(["country", "region", "world"] as const).map((s) => (
              <button key={s} onClick={() => setScope(s)} className={cn("rounded-full px-3 py-1 capitalize transition", scope === s ? "bg-primary text-primary-foreground shadow" : "text-muted-foreground hover:text-foreground")}>
                {s === "world" ? <span className="inline-flex items-center gap-1"><Globe2 className="size-3.5" />World</span> : s}
              </button>
            ))}
          </div>
        }
      >
        <div className="grid grid-cols-2 gap-2.5 md:grid-cols-3 xl:grid-cols-6">
          <StatTile label="Events near country" value={nf(Number(c.events_country ?? 0))} sub={`${nf(Number(c.events_open ?? 0))} open worldwide`} tone="danger" icon={<Activity className="size-4" />} />
          <StatTile label="Awaiting approval" value={nf(Number(c.tasks_pending ?? 0))} sub="tasks drafted by agents" tone="warning" icon={<Clock className="size-4" />} />
          <StatTile label="Figures to verify" value={nf(Number(c.claims_to_review ?? 0))} sub={`${nf(Number(c.claims_confirmed ?? 0))} confirmed`} tone="info" icon={<CheckCircle2 className="size-4" />} />
          <StatTile label="Field reports" value={nf(Number(c.reports_pending ?? 0))} sub="waiting for review" icon={<MapPin className="size-4" />} />
          <StatTile label="Displacement" value={Number(c.displaced_high) ? `${nf(Number(c.displaced_low))}–${nf(Number(c.displaced_high))}` : "—"} sub="model range, real events" tone="danger" icon={<Users className="size-4" />} />
          <StatTile label="Agent runs · 24h" value={nf(Number(c.agent_runs_24h ?? 0))} sub={`${nf(Number(c.intel_24h ?? 0))} intel items`} tone="success" icon={<Bot className="size-4" />} />
        </div>
      </LiveHero>

      <div className="grid gap-5 xl:grid-cols-[1fr_380px]">
        <Card className="overflow-hidden">
          <CardContent className="p-2">
            <State loading={all.loading} error={all.error}>
              <LiveMap events={scope === "world" ? all.data ?? [] : all.data ?? []} forecasts={scope === "world" ? [] : fcShown} view={scope} className="h-[460px]" />
            </State>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center justify-between text-sm">
              <span>Events near {ov.data?.country ?? "the country"}</span>
              <span className="text-muted-foreground text-xs font-normal">{realEvents.length} real · drill hidden</span>
            </CardTitle>
          </CardHeader>
          <CardContent className="flex max-h-[420px] flex-col gap-2 overflow-y-auto">
            <State loading={ov.loading} error={ov.error} empty={!realEvents.length && "No real events near the country right now. Switch to Drill to train."}>
              {realEvents.map((e) => (
                <div key={e.id} className="group rounded-lg border p-3 transition hover:border-primary/40 hover:shadow-sm">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="truncate text-sm font-semibold">{e.name}</div>
                      <div className="mt-1 flex flex-wrap items-center gap-1.5">
                        <HazardChip hazard={e.hazard} bn={lang === "bn"} />
                        <SeverityDots n={e.severity} />
                        <StatusPill s={e.status} />
                      </div>
                    </div>
                    <span className="text-muted-foreground shrink-0 font-mono text-[10px] uppercase">{SOURCE_LABEL[e.source] ?? e.source}</span>
                  </div>
                  <div className="text-muted-foreground mt-1.5 text-xs">
                    {e.distance_km != null && `${nf(e.distance_km)} km from centre · `}updated {ago(e.updated_at)}
                  </div>
                </div>
              ))}
            </State>
          </CardContent>
        </Card>
      </div>

      {scope === "world" && worldStats.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {worldStats.map(([h, n]) => (
            <div key={h} className="flex items-center gap-2 rounded-full border bg-card px-3 py-1 text-xs"><HazardChip hazard={h} /> <b className="tabular-nums">{n}</b></div>
          ))}
        </div>
      )}

      <OutlookStrip rows={out.data ?? []} loading={out.loading} error={out.error} />

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2"><CardTitle className="flex items-center gap-2 text-sm"><Bot className="size-4 text-primary" /> Agent activity</CardTitle></CardHeader>
          <CardContent className="flex flex-col gap-1.5">
            <State loading={runs.loading} error={runs.error}>
              {(runs.data ?? []).map((r) => (
                <div key={r.id} className="flex items-start gap-3 rounded-md px-2 py-1.5 hover:bg-muted/50">
                  <span className={cn("mt-1.5 size-2 shrink-0 rounded-full", r.status === "ok" ? "bg-emerald-500" : r.status === "error" ? "bg-red-500" : "bg-amber-500")} />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 text-sm font-medium capitalize">{r.agent_id.replace(/_/g, " ")} <span className="text-muted-foreground text-xs font-normal">{ago(r.started_at)}</span></div>
                    <div className="text-muted-foreground truncate text-xs">{r.summary}</div>
                  </div>
                  <StatusPill s={r.status} />
                </div>
              ))}
            </State>
            <Button asChild variant="ghost" size="sm" className="self-start"><Link href="/agents">All agents →</Link></Button>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2"><CardTitle className="flex items-center gap-2 text-sm"><Satellite className="size-4 text-primary" /> Source health</CardTitle></CardHeader>
          <CardContent>
            <State loading={src.loading} error={src.error}>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                {(src.data ?? []).map((s) => {
                  const ok = s.last_ok && (!s.last_error_at || new Date(s.last_ok) > new Date(s.last_error_at));
                  return (
                    <div key={s.source_id} className={cn("rounded-lg border p-2.5 text-xs", ok ? "border-emerald-500/30 bg-emerald-500/5" : "border-amber-500/30 bg-amber-500/5")} title={s.last_error ?? ""}>
                      <div className="flex items-center gap-1.5 font-semibold">
                        {ok ? <CheckCircle2 className="size-3.5 text-emerald-600" /> : <XCircle className="size-3.5 text-amber-600" />}
                        {SOURCE_LABEL[s.source_id] ?? s.source_id}
                      </div>
                      <div className="text-muted-foreground mt-0.5">{ok ? `${nf(s.last_count)} items · ${ago(s.last_ok)}` : (s.last_error ?? "").includes("Set ") ? "needs key / setup" : "unreachable"}</div>
                    </div>
                  );
                })}
              </div>
            </State>
            <Button asChild variant="ghost" size="sm" className="mt-2"><Link href="/intel"><Newspaper className="size-4" /> Intel feed →</Link></Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function tone(t: number | null, kind: "max" | "min") {
  if (t == null) return "";
  if (kind === "max") return t >= 40 ? "bg-red-500 text-white" : t >= 36 ? "bg-orange-400 text-black" : t >= 33 ? "bg-amber-200 text-black dark:bg-amber-900/60 dark:text-amber-100" : "";
  return t <= 8 ? "bg-blue-600 text-white" : t <= 10 ? "bg-sky-400 text-black" : t <= 13 ? "bg-sky-100 text-black dark:bg-sky-900/60 dark:text-sky-100" : "";
}

function OutlookStrip({ rows, loading, error }: { rows: Outlook[]; loading: boolean; error: string | null }) {
  const days = [...new Set(rows.map((r) => r.date))].sort().slice(0, 7);
  const locs = [...new Set(rows.map((r) => r.location))];
  const flagged = rows.filter((r) => r.flags.length).length;
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="flex flex-wrap items-center justify-between gap-2 text-sm">
          <span className="flex items-center gap-2"><ThermometerSun className="size-4 text-primary" /> 7-day outlook · heatwave, cold wave, heavy rain</span>
          <span className="text-muted-foreground text-xs font-normal">{flagged ? `${flagged} flagged location-days` : "no thresholds crossed"} · Open-Meteo</span>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <State loading={loading} error={error} empty={!rows.length && "Outlook not loaded yet."}>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-muted-foreground">
                  <th className="py-1 pr-3 text-left font-medium">Location</th>
                  {days.map((d) => <th key={d} className="px-1 py-1 text-center font-medium">{new Date(d).toLocaleDateString("en-GB", { weekday: "short", day: "numeric" })}</th>)}
                </tr>
              </thead>
              <tbody>
                {locs.map((l) => (
                  <tr key={l} className="border-t">
                    <td className="py-1 pr-3 font-medium whitespace-nowrap">{l}</td>
                    {days.map((d) => {
                      const r = rows.find((x) => x.location === l && x.date === d);
                      return (
                        <td key={d} className="px-1 py-1 text-center">
                          {r ? (
                            <div className="flex items-center justify-center gap-0.5 font-mono tabular-nums">
                              <span className={cn("rounded px-1", tone(r.tmax, "max"))}>{Math.round(r.tmax)}°</span>
                              <span className={cn("rounded px-1 text-muted-foreground", tone(r.tmin, "min"))}>{Math.round(r.tmin)}°</span>
                              {r.precip_mm >= 20 && <span className="rounded bg-blue-500/15 px-1 text-blue-600">{Math.round(r.precip_mm)}mm</span>}
                            </div>
                          ) : "—"}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="text-muted-foreground mt-2 text-[11px]">Max / min °C. Thresholds: mild heatwave ≥ 36°C, severe ≥ 40°C, cold wave ≤ 10°C, heavy rain ≥ 89 mm/day.</div>
        </State>
      </CardContent>
    </Card>
  );
}

export function SourceLink({ url }: { url?: string | null }) {
  if (!url) return null;
  return <a href={url} target="_blank" rel="noreferrer" className="text-primary inline-flex items-center gap-1 text-xs hover:underline">source <ExternalLink className="size-3" /></a>;
}
