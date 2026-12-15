"use client";

/* National Command console: every district of Bangladesh, every hazard, live.
   Durjog Watch-style operations layout: KPI strip, hazard bar, alert list, situation map, district panel, ticker. */

import dynamic from "next/dynamic";
import Link from "next/link";
import { useMemo, useState } from "react";
import {
  Bell, ChevronRight, CloudSun, ExternalLink, Eye, Gauge, Layers, MapPinned, Newspaper, Radio, Satellite, Search, ShieldAlert, TrendingUp, Users, Waves, X,
} from "lucide-react";
import { Bar, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { cn } from "@/lib/utils";
import { ago, nf, useApi, type LiveEvent, type Overview } from "@/lib/live";
import { useBeacon } from "@/lib/store";
import {
  HAZARDS, HZ, LEVELS, levelColor, levelOf, topCells, type DistrictDetail, type HazardId, type National, type NatDistrict, type RiverPoint,
} from "@/lib/national";
import type { GibsMeta, Overlay } from "@/components/national/national-map";

const NationalMap = dynamic(() => import("@/components/national/national-map"), {
  ssr: false,
  loading: () => <div className="grid h-full place-items-center text-xs text-[var(--muted-foreground)]"><div className="radar" /></div>,
});

const OVERLAYS: { id: Overlay; label: string }[] = [
  { id: "none", label: "No satellite" },
  { id: "ir", label: "Himawari-9 infrared (clouds)" },
  { id: "rain", label: "GPM IMERG rain rate" },
  { id: "flood", label: "VIIRS flood map, 3-day" },
  { id: "truecolor", label: "VIIRS true colour" },
  { id: "night", label: "Night lights" },
];

export function NationalConsole() {
  const lang = useBeacon((s) => s.lang);
  const bn = lang === "bn";
  const nat = useApi<National>("/v1/national", 60_000);
  const ev = useApi<LiveEvent[]>("/v1/events?scope=country", 120_000);
  const ov = useApi<Overview>("/v1/overview", 60_000);
  const gibs = useApi<{ layers: GibsMeta }>("/v1/gibs", 0);
  const [hazard, setHazard] = useState<HazardId | "all">("all");
  const [selected, setSelected] = useState<string | null>(null);
  const [q, setQ] = useState("");
  const [minLevel, setMinLevel] = useState(1);
  const [layers, setLayers] = useState({ rivers: true, events: true, labels: true });
  const [overlay, setOverlay] = useState<Overlay>("none");

  const districts = useMemo(() => nat.data?.districts ?? [], [nat.data]);
  const rivers = nat.data?.rivers ?? [];
  const events = useMemo(() => (ev.data ?? []).filter((e) => !e.is_simulation), [ev.data]);

  const hzCounts = useMemo(() => {
    const m: Record<string, number> = {};
    for (const h of HAZARDS) m[h.id] = districts.filter((d) => (d.hazards[h.id]?.level ?? 0) >= 2).length;
    return m;
  }, [districts]);

  const levelCounts = useMemo(() => {
    const c = [0, 0, 0, 0, 0];
    for (const d of districts) c[levelOf(d, hazard)]++;
    return c;
  }, [districts, hazard]);

  const list = useMemo(() => {
    const t = q.trim().toLowerCase();
    return districts
      .filter((d) => levelOf(d, hazard) >= minLevel)
      .filter((d) => !t || d.name.toLowerCase().includes(t) || d.bn.includes(q.trim()) || d.division.toLowerCase().includes(t))
      .sort((a, b) => levelOf(b, hazard) - levelOf(a, hazard) || (b.population_est ?? 0) - (a.population_est ?? 0));
  }, [districts, hazard, minLevel, q]);

  const peoplePop = useMemo(() => districts.filter((d) => levelOf(d, hazard) >= 2).reduce((s, d) => s + (d.population_est ?? 0), 0), [districts, hazard]);
  const sel = districts.find((d) => d.name === selected) ?? null;
  const ticker = useMemo(
    () => districts.flatMap((d) => topCells(d, 2).filter(([, c]) => c.level >= 2).map(([h, c]) => ({ d, h, c }))).sort((a, b) => b.c.level - a.c.level).slice(0, 24),
    [districts]
  );

  return (
    <div className="ops-console flex h-full min-h-[720px] flex-col bg-[var(--background)] text-[var(--foreground)]">
      {/* KPI strip */}
      <section className="grid grid-cols-2 gap-px border-b border-[var(--border)] bg-[var(--border)] md:grid-cols-4 xl:grid-cols-8">
        <Kpi tone="l4" label={bn ? "মহাবিপদ" : "Severe"} value={levelCounts[4]} sub="districts" />
        <Kpi tone="l3" label={bn ? "বিপদ" : "Warning"} value={levelCounts[3]} sub="districts" />
        <Kpi tone="l2" label={bn ? "সতর্কতা" : "Advisory"} value={levelCounts[2]} sub="districts" />
        <Kpi tone="l1" label={bn ? "নজরে" : "Watch"} value={levelCounts[1]} sub={`${levelCounts[0]} normal`} />
        <Kpi tone="info" label={bn ? "ঝুঁকিতে মানুষ" : "People in advisory+"} value={peoplePop ? `${(peoplePop / 1e6).toFixed(1)}M` : "0"} sub="district population, approx." icon={<Users className="size-3.5" />} />
        <Kpi tone="info" label={bn ? "নদী বাড়ছে" : "Rivers rising"} value={nat.data?.summary.rivers_rising ?? "–"} sub={`of ${rivers.length} GloFAS points`} icon={<Waves className="size-3.5" />} />
        <Kpi tone="ok" label={bn ? "সক্রিয় ঘটনা" : "Events near BD"} value={events.length} sub="GDACS · USGS · EONET" icon={<Radio className="size-3.5" />} />
        <Link href="/prepare" className="contents">
          <Kpi tone="warn" label={bn ? "অনুমোদন বাকি" : "Awaiting approval"} value={nf(Number(ov.data?.counts.tasks_pending ?? 0))} sub={`${nf(Number(ov.data?.counts.intel_24h ?? 0))} news items · 24h`} icon={<Bell className="size-3.5" />} />
        </Link>
      </section>

      {/* hazard bar */}
      <section className="flex items-center gap-1.5 overflow-x-auto border-b border-[var(--border)] bg-[var(--card)] px-3 py-2 scrollbar-thin">
        <HzChip active={hazard === "all"} onClick={() => setHazard("all")} color="#2E3192" label={bn ? "সব দুর্যোগ" : "All hazards"} count={districts.filter((d) => d.max_level >= 2).length} />
        <span className="mx-1 h-5 w-px shrink-0 bg-[var(--border)]" />
        {HAZARDS.map((h) => (
          <HzChip key={h.id} active={hazard === h.id} onClick={() => setHazard(hazard === h.id ? "all" : h.id)} color={h.color} label={bn ? h.bn : h.en} count={hzCounts[h.id]} Icon={h.icon} />
        ))}
      </section>

      <div className="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-[320px_1fr] 2xl:grid-cols-[330px_1fr_380px]">
        {/* alert list */}
        <aside className="flex min-h-0 flex-col border-r border-[var(--border)] bg-[var(--card)] max-lg:max-h-[420px]">
          <div className="flex items-center justify-between px-3 pt-3 pb-2">
            <h2 className="font-display text-[13px] font-bold tracking-wide uppercase">{bn ? "জেলা সতর্কতা" : "District alerts"}</h2>
            <span className="font-mono text-[11px] text-[var(--muted-foreground)]">{list.length}/64</span>
          </div>
          <div className="flex flex-col gap-2 px-3 pb-2">
            <label className="relative">
              <Search className="absolute top-1/2 left-2.5 size-3.5 -translate-y-1/2 text-[var(--muted-foreground)]" />
              <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="District or division · জেলা" className="h-8 w-full rounded-md border border-[var(--input)] bg-[var(--background)] pr-2 pl-8 text-[12.5px] outline-none focus:border-[var(--ring)]" />
            </label>
            <div className="flex gap-1 rounded-md bg-[var(--background)] p-0.5 text-[11px] font-semibold">
              {[0, 1, 2, 3].map((n) => (
                <button key={n} onClick={() => setMinLevel(n)} className={cn("flex-1 rounded px-1.5 py-1 transition", minLevel === n ? "bg-[var(--accent)] text-[var(--accent-foreground)]" : "text-[var(--muted-foreground)] hover:text-[var(--foreground)]")}>
                  {n === 0 ? "All 64" : `${LEVELS[n].en}+`}
                </button>
              ))}
            </div>
          </div>
          <ul className="min-h-0 flex-1 overflow-y-auto px-2 pb-3">
            {nat.loading && <li className="p-6 text-center text-xs text-[var(--muted-foreground)]">Scanning 64 districts…</li>}
            {nat.error && <li className="m-2 rounded-md border border-[var(--danger)] p-3 text-xs text-[var(--danger)]">{nat.error}</li>}
            {!nat.loading && !list.length && !nat.error && (
              <li className="p-6 text-center text-xs text-[var(--muted-foreground)]">No district at this level for {hazard === "all" ? "any hazard" : HZ[hazard].en}. Good news.</li>
            )}
            {list.map((d) => (
              <AlertRow key={d.name} d={d} hazard={hazard} bn={bn} active={d.name === selected} onClick={() => setSelected(d.name === selected ? null : d.name)} />
            ))}
          </ul>
        </aside>

        {/* map */}
        <section className="relative min-h-[460px]">
          <NationalMap
            className="absolute inset-0"
            districts={districts}
            rivers={rivers}
            events={events}
            hazard={hazard}
            selected={selected}
            onSelect={(n) => setSelected(n)}
            layers={layers}
            overlay={overlay}
            gibsMeta={gibs.data?.layers}
          />
          <div className="pointer-events-none absolute top-3 left-3 z-[500] flex flex-col gap-2">
            <div className="ops-glass pointer-events-auto rounded-lg px-3 py-2">
              <div className="font-display text-[11px] font-bold tracking-[.12em] text-[var(--muted-foreground)] uppercase">{hazard === "all" ? (bn ? "সর্বোচ্চ ঝুঁকি" : "Highest live level") : bn ? HZ[hazard].bn : HZ[hazard].en}</div>
              <div className="mt-1.5 flex items-center gap-1">
                {LEVELS.map((l) => (
                  <span key={l.n} className="flex items-center gap-1 text-[10.5px]">
                    <i className="inline-block size-2.5 rounded-sm" style={{ background: l.n ? l.color : "transparent", border: l.n ? 0 : "1px solid #2E3192" }} />
                    <span className="mr-1.5 text-[var(--muted-foreground)]">{bn ? l.bn : l.en}</span>
                  </span>
                ))}
              </div>
              <div className="mt-1 text-[10.5px] text-[var(--muted-foreground)]">Updated {nat.data?.updated_at ? ago(nat.data.updated_at) : "—"} · every 30 min</div>
            </div>
          </div>
          <details className="ops-glass absolute top-3 right-3 z-[500] w-60 rounded-lg text-[12px]">
            <summary className="flex cursor-pointer items-center gap-2 px-3 py-2 font-semibold select-none"><Layers className="size-3.5" />Layers</summary>
            <div className="flex flex-col gap-1.5 border-t border-[var(--border)] px-3 py-2">
              {([["labels", "District level labels"], ["rivers", "River points (GloFAS)"], ["events", "Hazard events"]] as const).map(([k, label]) => (
                <label key={k} className="flex items-center gap-2">
                  <input type="checkbox" checked={layers[k]} onChange={(e) => setLayers({ ...layers, [k]: e.target.checked })} className="accent-[var(--primary)]" />
                  {label}
                </label>
              ))}
              <div className="mt-1 flex items-center gap-1.5 text-[10.5px] font-bold tracking-wider text-[var(--muted-foreground)] uppercase"><Satellite className="size-3" />NASA GIBS satellite</div>
              {OVERLAYS.map((o) => (
                <label key={o.id} className="flex items-center gap-2">
                  <input type="radio" name="ovl" checked={overlay === o.id} onChange={() => setOverlay(o.id)} className="accent-[var(--primary)]" />
                  {o.label}
                </label>
              ))}
            </div>
          </details>
          {sel && (
            <div className="absolute right-3 bottom-3 left-3 z-[500] 2xl:hidden">
              <div className="ops-glass max-h-[46vh] overflow-y-auto rounded-xl">
                <DistrictPanel d={sel} bn={bn} onClose={() => setSelected(null)} />
              </div>
            </div>
          )}
        </section>

        {/* right panel */}
        <aside className="hidden min-h-0 overflow-y-auto border-l border-[var(--border)] bg-[var(--card)] 2xl:block">
          {sel ? <DistrictPanel d={sel} bn={bn} onClose={() => setSelected(null)} /> : <NationalPanel districts={districts} rivers={rivers} bn={bn} onPick={setSelected} hazard={hazard} />}
        </aside>
      </div>

      {/* ticker */}
      <footer className="flex h-9 items-center gap-3 overflow-hidden border-t border-[var(--border)] bg-[var(--card)] px-3 text-[12px]">
        <span className="flex shrink-0 items-center gap-1.5 font-semibold text-[var(--danger)]"><span className="live-dot" />LIVE</span>
        <div className="ticker relative min-w-0 flex-1 overflow-hidden">
          <div className="ticker-track">
            {(ticker.length ? [...ticker, ...ticker] : []).map((t, i) => (
              <button key={i} onClick={() => setSelected(t.d.name)} className="mr-8 inline-flex items-center gap-1.5 whitespace-nowrap">
                <i className="size-2 rounded-full" style={{ background: levelColor(t.c.level) }} />
                <b>{bn ? t.d.bn : t.d.name}</b>
                <span className="text-[var(--muted-foreground)]">{bn ? HZ[t.h].bn : HZ[t.h].en} · {t.c.reasons[0]?.text ?? LEVELS[t.c.level].en}</span>
              </button>
            ))}
            {!ticker.length && <span className="text-[var(--muted-foreground)]">No advisories in force. All 64 districts at watch or normal.</span>}
          </div>
        </div>
        <span className="hidden shrink-0 text-[11px] text-[var(--muted-foreground)] md:inline">Public data · not an official warning · decisions need a named officer</span>
      </footer>
    </div>
  );
}

function Kpi({ label, value, sub, tone, icon }: { label: string; value: React.ReactNode; sub?: string; tone: "l1" | "l2" | "l3" | "l4" | "info" | "ok" | "warn"; icon?: React.ReactNode }) {
  return (
    <div className={cn("kpi-tile bg-[var(--card)] px-3 py-2.5", `kpi-${tone}`)}>
      <div className="flex items-center gap-1.5 text-[10.5px] font-bold tracking-[.08em] text-[var(--muted-foreground)] uppercase">{icon}{label}</div>
      <div className="kpi-value font-display mt-0.5 text-[26px] leading-none font-extrabold tabular-nums">{value}</div>
      {sub && <div className="mt-1 truncate text-[10.5px] text-[var(--muted-foreground)]">{sub}</div>}
    </div>
  );
}

function HzChip({ active, onClick, color, label, count, Icon }: { active: boolean; onClick: () => void; color: string; label: string; count: number; Icon?: React.ComponentType<{ className?: string }> }) {
  return (
    <button
      onClick={onClick}
      className={cn("flex shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-1 text-[12px] font-semibold transition", active ? "text-white shadow-[0_0_0_3px_color-mix(in_srgb,var(--c)_25%,transparent)]" : "border-[var(--border)] text-[var(--muted-foreground)] hover:border-[var(--c)] hover:text-[var(--foreground)]")}
      style={{ ["--c" as string]: color, background: active ? color : undefined, borderColor: active ? color : undefined }}
    >
      {Icon ? <Icon className="size-3.5" /> : <i className="size-2 rounded-full" style={{ background: color }} />}
      {label}
      {count > 0 && <span className={cn("rounded-full px-1.5 font-mono text-[10.5px]", active ? "bg-black/25" : "bg-[var(--muted)] text-[var(--foreground)]")}>{count}</span>}
    </button>
  );
}

function AlertRow({ d, hazard, bn, active, onClick }: { d: NatDistrict; hazard: HazardId | "all"; bn: boolean; active: boolean; onClick: () => void }) {
  const lv = levelOf(d, hazard);
  const cells = hazard === "all" ? topCells(d, 4) : d.hazards[hazard] ? [[hazard, d.hazards[hazard]!] as const] : [];
  const reason = cells[0]?.[1].reasons[0]?.text;
  return (
    <li>
      <button onClick={onClick} className={cn("alert-row group relative mb-1.5 w-full overflow-hidden rounded-lg border bg-[var(--background)] p-2.5 pl-3.5 text-left transition", active ? "border-[var(--ring)] shadow-[0_0_0_2px_color-mix(in_srgb,var(--ring)_30%,transparent)]" : "border-[var(--border)] hover:border-[var(--input)]")}>
        <span className="absolute inset-y-0 left-0 w-1" style={{ background: levelColor(lv) }} />
        <div className="flex items-center justify-between gap-2">
          <div className="min-w-0">
            <div className="truncate text-[13.5px] font-bold">{bn ? d.bn : d.name} <span className="text-[11px] font-normal text-[var(--muted-foreground)]">{bn ? d.name : d.bn}</span></div>
            <div className="text-[10.5px] text-[var(--muted-foreground)]">{d.division} · {d.population_est ? `${(d.population_est / 1e6).toFixed(1)}M people` : ""}</div>
          </div>
          <span className="lv-pill shrink-0" style={{ background: levelColor(lv), color: lv === 1 ? "#1a1a1a" : "#fff" }}>{bn ? LEVELS[lv].bn : LEVELS[lv].en}</span>
        </div>
        {cells.length > 0 && (
          <div className="mt-1.5 flex flex-wrap gap-1">
            {cells.map(([h, c]) => {
              const H = HZ[h as HazardId];
              return (
                <span key={h} className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10.5px] font-semibold" style={{ background: `color-mix(in srgb, ${H.color} 16%, transparent)`, color: `color-mix(in srgb, ${H.color} 62%, #141c24)` }}>
                  <H.icon className="size-3" />{bn ? H.bn : H.en}
                  <i className="ml-0.5 size-1.5 rounded-full" style={{ background: levelColor(c.level) }} />
                </span>
              );
            })}
          </div>
        )}
        {reason && <p className="mt-1.5 line-clamp-2 text-[11.5px] leading-snug text-[var(--muted-foreground)]">{reason}</p>}
      </button>
    </li>
  );
}

function DistrictPanel({ d, bn, onClose }: { d: NatDistrict; bn: boolean; onClose: () => void }) {
  const det = useApi<DistrictDetail>(`/v1/national/districts/${encodeURIComponent(d.name)}`, 120_000);
  const cells = HAZARDS.map((h) => ({ h, c: d.hazards[h.id] ?? { level: 0, exposure: 0, reasons: [] } })).sort((a, b) => b.c.level - a.c.level || b.c.exposure - a.c.exposure);
  const w = d.weather;
  const chart = w?.series ? w.series.time.map((t, i) => ({ day: new Date(t + "T00:00:00").toLocaleDateString("en-GB", { weekday: "short", day: "numeric" }), rain: w.series.rain[i] ?? 0, tmax: w.series.tmax[i], tmin: w.series.tmin[i] })) : [];
  return (
    <div className="flex flex-col">
      <div className="district-hero relative overflow-hidden border-b border-[var(--border)] px-4 pt-4 pb-3" style={{ ["--c" as string]: levelColor(d.max_level) }}>
        <button onClick={onClose} className="absolute top-3 right-3 rounded p-1 text-[var(--muted-foreground)] hover:bg-[var(--muted)]" aria-label="Close"><X className="size-4" /></button>
        <div className="text-[10.5px] font-bold tracking-[.14em] text-[var(--muted-foreground)] uppercase">{d.division} division</div>
        <div className="font-display text-[24px] leading-tight font-extrabold">{d.name} <span className="bn text-[18px] font-semibold text-[var(--muted-foreground)]">{d.bn}</span></div>
        <div className="mt-2 flex flex-wrap items-center gap-2 text-[11.5px]">
          <span className="lv-pill" style={{ background: levelColor(d.max_level), color: d.max_level === 1 ? "#1a1a1a" : "#fff" }}>{LEVELS[d.max_level].en} · {LEVELS[d.max_level].bn}</span>
          {d.population_est && <span className="text-[var(--muted-foreground)]">≈ {(d.population_est / 1e6).toFixed(2)}M people</span>}
          {det.data?.area_km2 && <span className="text-[var(--muted-foreground)]">{nf(det.data.area_km2)} km²</span>}
        </div>
      </div>

      {w && (
        <div className="grid grid-cols-4 gap-px border-b border-[var(--border)] bg-[var(--border)] text-center">
          <Mini label="Max" value={`${w.tmax?.toFixed(0)}°`} />
          <Mini label="Min" value={`${w.tmin?.toFixed(0)}°`} />
          <Mini label="Rain 3d" value={`${w.rain_3day?.toFixed(0)}mm`} />
          <Mini label="Gust" value={`${w.gust_max?.toFixed(0)}`} unit="km/h" />
        </div>
      )}
      {chart.length > 0 && (
        <div className="border-b border-[var(--border)] px-2 pt-3 pb-1">
          <div className="px-2 text-[10.5px] font-bold tracking-[.1em] text-[var(--muted-foreground)] uppercase"><CloudSun className="mr-1 inline size-3" />7-day outlook · Open-Meteo</div>
          <div className="h-[130px]">
            <ResponsiveContainer>
              <ComposedChart data={chart} margin={{ top: 8, right: 8, bottom: 0, left: -18 }}>
                <XAxis dataKey="day" tick={{ fontSize: 10, fill: "#56636F" }} axisLine={false} tickLine={false} />
                <YAxis yAxisId="r" tick={{ fontSize: 10, fill: "#56636F" }} axisLine={false} tickLine={false} />
                <YAxis yAxisId="t" orientation="right" hide domain={["dataMin - 3", "dataMax + 3"]} />
                <Tooltip contentStyle={{ background: "#ffffff", border: "1px solid #d9dfe7", borderRadius: 8, fontSize: 12 }} />
                <Bar yAxisId="r" dataKey="rain" name="Rain mm" fill="#3E8EF7" radius={[3, 3, 0, 0]} />
                <Line yAxisId="t" dataKey="tmax" name="Max °C" stroke="#F08A24" strokeWidth={2} dot={false} />
                <Line yAxisId="t" dataKey="tmin" name="Min °C" stroke="#1F6FC0" strokeWidth={2} dot={false} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="px-4 py-3">
        <div className="mb-2 flex items-center gap-1.5 text-[10.5px] font-bold tracking-[.1em] text-[var(--muted-foreground)] uppercase"><Gauge className="size-3" />All 16 hazards · live level vs. baseline exposure</div>
        <div className="flex flex-col gap-1">
          {cells.map(({ h, c }) => (
            <details key={h.id} className="hz-line group rounded-md" open={c.level >= 3}>
              <summary className="flex cursor-pointer items-center gap-2 rounded-md px-1.5 py-1 hover:bg-[var(--muted)]">
                <h.icon className="size-3.5 shrink-0" style={{ color: h.color }} />
                <span className="w-[112px] shrink-0 truncate text-[12px]">{bn ? h.bn : h.en}</span>
                <span className="flex flex-1 gap-0.5">
                  {[1, 2, 3, 4].map((n) => <i key={n} className="h-2 flex-1 rounded-[2px]" style={{ background: c.level >= n ? levelColor(c.level) : "var(--muted)" }} />)}
                </span>
                <span className="w-14 text-right text-[10.5px] text-[var(--muted-foreground)]" title="Indicative baseline exposure, not an official risk map">exp {"●".repeat(c.exposure)}{"○".repeat(3 - c.exposure)}</span>
              </summary>
              {c.reasons.length > 0 && (
                <ul className="mt-0.5 mb-1.5 ml-7 flex flex-col gap-1">
                  {c.reasons.map((r, i) => (
                    <li key={i} className="text-[11.5px] leading-snug"><span className="mr-1 rounded bg-[var(--muted)] px-1 font-mono text-[10px]">{r.source}</span>{r.text}</li>
                  ))}
                </ul>
              )}
            </details>
          ))}
        </div>
      </div>

      {!!det.data?.rivers.length && (
        <div className="border-t border-[var(--border)] px-4 py-3">
          <div className="mb-2 text-[10.5px] font-bold tracking-[.1em] text-[var(--muted-foreground)] uppercase"><Waves className="mr-1 inline size-3" />Rivers serving this district</div>
          {det.data.rivers.map((r) => <RiverRow key={r.id} r={r} />)}
        </div>
      )}

      <div className="border-t border-[var(--border)] px-4 py-3">
        <div className="mb-2 text-[10.5px] font-bold tracking-[.1em] text-[var(--muted-foreground)] uppercase"><Newspaper className="mr-1 inline size-3" />News mentioning {d.name}</div>
        {det.loading && <div className="text-xs text-[var(--muted-foreground)]">Loading…</div>}
        {!det.loading && !det.data?.intel.length && <div className="text-xs text-[var(--muted-foreground)]">No disaster news geolocated here in the collection window.</div>}
        <ul className="flex flex-col gap-1.5">
          {det.data?.intel.slice(0, 6).map((n) => (
            <li key={n.id}>
              <a href={n.url} target="_blank" rel="noopener" className="group block rounded-md border border-[var(--border)] p-2 hover:border-[var(--input)]">
                <div className={cn("line-clamp-2 text-[12px] leading-snug group-hover:text-[var(--ring)]", n.lang === "bn" && "bn")}>{n.title}</div>
                <div className="mt-0.5 flex items-center gap-1.5 text-[10.5px] text-[var(--muted-foreground)]">
                  {n.hazard && HZ[n.hazard as HazardId] && <span style={{ color: `color-mix(in srgb, ${HZ[n.hazard as HazardId].color} 62%, #141c24)` }}>{HZ[n.hazard as HazardId].en}</span>}
                  <span>{n.source_name}</span>· <span>{n.published_at ? ago(n.published_at) : ""}</span><ExternalLink className="ml-auto size-3" />
                </div>
              </a>
            </li>
          ))}
        </ul>
      </div>

      <div className="flex gap-2 border-t border-[var(--border)] px-4 py-3">
        <Link href="/prepare" className="flex flex-1 items-center justify-center gap-1.5 rounded-md bg-[var(--primary)] px-3 py-2 text-[12.5px] font-semibold text-white hover:opacity-90"><ShieldAlert className="size-4" />Tasks to approve</Link>
        <Link href={`/districts?d=${encodeURIComponent(d.name)}`} className="flex items-center justify-center gap-1 rounded-md border border-[var(--input)] px-3 py-2 text-[12.5px] font-semibold hover:bg-[var(--muted)]"><MapPinned className="size-4" />Matrix</Link>
      </div>
    </div>
  );
}

function Mini({ label, value, unit }: { label: string; value: string; unit?: string }) {
  return (
    <div className="bg-[var(--card)] py-2">
      <div className="font-display text-[17px] font-extrabold tabular-nums">{value}{unit && <span className="ml-0.5 text-[10px] font-normal text-[var(--muted-foreground)]">{unit}</span>}</div>
      <div className="text-[10px] tracking-wider text-[var(--muted-foreground)] uppercase">{label}</div>
    </div>
  );
}

function RiverRow({ r }: { r: RiverPoint }) {
  const q = (r.series?.q ?? []).filter((v): v is number => v != null);
  const mx = Math.max(...q, 1), mn = Math.min(...q, 0);
  const pts = q.map((v, i) => `${(i / Math.max(1, q.length - 1)) * 100},${28 - ((v - mn) / Math.max(1, mx - mn)) * 26}`).join(" ");
  const col = r.status === "alert" ? "#E5484D" : r.status === "rising" ? "#F08A24" : r.status === "falling" ? "#3FC57E" : "#8693A0";
  return (
    <div className="mb-1.5 flex items-center gap-2 rounded-md border border-[var(--border)] p-2">
      <div className="min-w-0 flex-1">
        <div className="truncate text-[12.5px] font-semibold">{r.river} <span className="font-normal text-[var(--muted-foreground)]">at {r.name}</span></div>
        <div className="font-mono text-[10.5px] text-[var(--muted-foreground)]">{nf(Math.round(r.now_q ?? 0))} m³/s · <span style={{ color: col }}>{r.status} {r.trend_pct != null ? `${r.trend_pct > 0 ? "+" : ""}${r.trend_pct}%` : ""}</span></div>
      </div>
      <svg viewBox="0 0 100 30" className="h-7 w-24 shrink-0" preserveAspectRatio="none" aria-hidden><polyline points={pts} fill="none" stroke={col} strokeWidth="2" vectorEffect="non-scaling-stroke" /></svg>
    </div>
  );
}

function NationalPanel({ districts, rivers, bn, onPick, hazard }: { districts: NatDistrict[]; rivers: RiverPoint[]; bn: boolean; onPick: (n: string) => void; hazard: HazardId | "all" }) {
  const byHz = HAZARDS.map((h) => {
    const lv = [0, 0, 0, 0, 0];
    for (const d of districts) lv[d.hazards[h.id]?.level ?? 0]++;
    return { h, lv };
  }).sort((a, b) => b.lv[4] * 1000 + b.lv[3] * 100 + b.lv[2] * 10 + b.lv[1] - (a.lv[4] * 1000 + a.lv[3] * 100 + a.lv[2] * 10 + a.lv[1]));
  const divisions = Array.from(new Set(districts.map((d) => d.division))).sort().map((div) => {
    const ds = districts.filter((d) => d.division === div);
    return { div, max: Math.max(0, ...ds.map((d) => levelOf(d, hazard))), n: ds.filter((d) => levelOf(d, hazard) >= 2).length, total: ds.length };
  });
  return (
    <div className="flex flex-col">
      <div className="national-hero border-b border-[var(--border)] px-4 pt-4 pb-3">
        <div className="text-[10.5px] font-bold tracking-[.14em] text-[var(--muted-foreground)] uppercase">Bangladesh · 8 divisions · 64 districts</div>
        <div className="font-display mt-0.5 text-[20px] leading-tight font-extrabold">{bn ? "জাতীয় দুর্যোগ পরিস্থিতি" : "National hazard picture"}</div>
        <p className="mt-1 text-[11.5px] text-[var(--muted-foreground)]">Click any district on the map or in the list. Levels come from live weather, river, quake, cyclone and news signals; each shows its reason.</p>
      </div>
      <div className="px-4 py-3">
        <div className="mb-2 text-[10.5px] font-bold tracking-[.1em] text-[var(--muted-foreground)] uppercase">Divisions</div>
        <div className="grid grid-cols-2 gap-1.5">
          {divisions.map((v) => (
            <div key={v.div} className="rounded-md border border-[var(--border)] p-2" style={{ boxShadow: `inset 3px 0 0 ${levelColor(v.max)}` }}>
              <div className="text-[12.5px] font-semibold">{v.div}</div>
              <div className="text-[10.5px] text-[var(--muted-foreground)]">{v.n}/{v.total} at advisory+ · max {LEVELS[v.max].en}</div>
            </div>
          ))}
        </div>
      </div>
      <div className="border-t border-[var(--border)] px-4 py-3">
        <div className="mb-2 text-[10.5px] font-bold tracking-[.1em] text-[var(--muted-foreground)] uppercase"><TrendingUp className="mr-1 inline size-3" />Hazards by districts affected</div>
        {byHz.map(({ h, lv }) => (
          <div key={h.id} className="mb-1 flex items-center gap-2">
            <h.icon className="size-3.5 shrink-0" style={{ color: h.color }} />
            <span className="w-[104px] shrink-0 truncate text-[12px]">{bn ? h.bn : h.en}</span>
            <div className="flex h-2.5 flex-1 overflow-hidden rounded-sm bg-[var(--muted)]">
              {[4, 3, 2, 1].map((n) => lv[n] > 0 && <i key={n} style={{ width: `${(lv[n] / 64) * 100}%`, background: levelColor(n) }} title={`${lv[n]} ${LEVELS[n].en}`} />)}
            </div>
            <span className="w-6 text-right font-mono text-[10.5px] text-[var(--muted-foreground)]">{lv[1] + lv[2] + lv[3] + lv[4] || ""}</span>
          </div>
        ))}
      </div>
      <div className="border-t border-[var(--border)] px-4 py-3">
        <div className="mb-2 flex items-center justify-between text-[10.5px] font-bold tracking-[.1em] text-[var(--muted-foreground)] uppercase"><span><Waves className="mr-1 inline size-3" />Main rivers · GloFAS</span><Eye className="size-3" /></div>
        {rivers.map((r) => (
          <button key={r.id} className="block w-full text-left" onClick={() => r.districts[0] && onPick(r.districts[0])}><RiverRow r={r} /></button>
        ))}
        <p className="mt-1 text-[10.5px] text-[var(--muted-foreground)]">Model discharge, not FFWC gauge levels. FFWC/BMD feeds need a data-sharing agreement.</p>
      </div>
      <Link href="/districts" className="mx-4 mb-4 flex items-center justify-center gap-1 rounded-md border border-[var(--input)] py-2 text-[12.5px] font-semibold hover:bg-[var(--muted)]">Open the 64 × 16 risk matrix <ChevronRight className="size-4" /></Link>
    </div>
  );
}
