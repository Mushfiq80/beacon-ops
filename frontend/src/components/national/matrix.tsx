"use client";

/* 64 districts x 16 hazards: the whole country on one screen. Colour = live level, dot = baseline exposure. */

import { useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Grid3x3, Search } from "lucide-react";
import { cn } from "@/lib/utils";
import { ago, useApi } from "@/lib/live";
import { useBeacon } from "@/lib/store";
import { HAZARDS, LEVELS, levelColor, type National } from "@/lib/national";

export function RiskMatrix() {
  const bn = useBeacon((s) => s.lang) === "bn";
  const nat = useApi<National>("/v1/national", 120_000);
  const focus = useSearchParams().get("d");
  const [sort, setSort] = useState<"division" | "level" | "name">("level");
  const [q, setQ] = useState("");
  const [showExposure, setShowExposure] = useState(true);

  const rows = useMemo(() => {
    const t = q.trim().toLowerCase();
    const ds = (nat.data?.districts ?? []).filter((d) => !t || d.name.toLowerCase().includes(t) || d.bn.includes(q.trim()) || d.division.toLowerCase().includes(t));
    const score = (d: (typeof ds)[number]) => HAZARDS.reduce((s, h) => s + (d.hazards[h.id]?.level ?? 0) ** 2, 0);
    return [...ds].sort((a, b) =>
      sort === "division" ? a.division.localeCompare(b.division) || a.name.localeCompare(b.name)
        : sort === "name" ? a.name.localeCompare(b.name)
          : b.max_level - a.max_level || score(b) - score(a)
    );
  }, [nat.data, sort, q]);

  return (
    <div className="flex min-h-full flex-col bg-[var(--background)] text-[var(--foreground)]">
      <div className="national-hero border-b border-[var(--border)] px-5 pt-5 pb-4">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <div className="text-[11px] font-bold tracking-[.14em] text-[var(--muted-foreground)] uppercase"><Grid3x3 className="mr-1 inline size-3.5" />National risk matrix · updated {nat.data?.updated_at ? ago(nat.data.updated_at) : "—"}</div>
            <h1 className="font-display mt-1 text-[26px] leading-tight font-extrabold">{bn ? "৬৪ জেলা × ১৬ দুর্যোগ" : "64 districts × 16 hazards, live"}</h1>
            <p className="mt-1 max-w-2xl text-[12.5px] text-[var(--muted-foreground)]">Each cell is the live level from weather, rivers, quakes, cyclones and news. The dot is the indicative baseline exposure (not an official risk map). Hover a cell to see why.</p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-[12px]">
            <label className="relative">
              <Search className="absolute top-1/2 left-2.5 size-3.5 -translate-y-1/2 text-[var(--muted-foreground)]" />
              <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Filter district or division" className="h-8 w-52 rounded-md border border-[var(--input)] bg-[var(--card)] pr-2 pl-8 outline-none focus:border-[var(--ring)]" />
            </label>
            <div className="flex rounded-md bg-[var(--card)] p-0.5 font-semibold">
              {(["level", "division", "name"] as const).map((s) => (
                <button key={s} onClick={() => setSort(s)} className={cn("rounded px-2.5 py-1 capitalize", sort === s ? "bg-[var(--accent)] text-[var(--accent-foreground)]" : "text-[var(--muted-foreground)]")}>{s === "level" ? "Most at risk" : s}</button>
              ))}
            </div>
            <label className="flex items-center gap-1.5 text-[var(--muted-foreground)]"><input type="checkbox" checked={showExposure} onChange={(e) => setShowExposure(e.target.checked)} className="accent-[var(--primary)]" />exposure dots</label>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-3 text-[11px]">
          {LEVELS.map((l) => <span key={l.n} className="flex items-center gap-1.5"><i className="inline-block size-3 rounded-sm" style={{ background: l.color }} />{l.en} · {l.bn}</span>)}
        </div>
      </div>
      <div className="flex-1 overflow-auto px-3 py-3">
        {nat.error && <div className="m-3 rounded-md border border-[var(--danger)] p-3 text-xs text-[var(--danger)]">{nat.error}</div>}
        <table className="matrix w-full border-separate border-spacing-[2px] text-[12px]">
          <thead className="sticky top-0 z-10 bg-[var(--background)]">
            <tr>
              <th className="w-44 px-2 py-2 text-left text-[10.5px] font-bold tracking-wider text-[var(--muted-foreground)] uppercase">District</th>
              {HAZARDS.map((h) => (
                <th key={h.id} className="h-28 min-w-9 align-bottom" title={h.en}>
                  <div className="flex flex-col items-center gap-1">
                    <span className="[writing-mode:vertical-rl] rotate-180 text-[11px] font-semibold whitespace-nowrap">{bn ? h.bn : h.en}</span>
                    <h.icon className="size-3.5" style={{ color: h.color }} />
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((d) => (
              <tr key={d.name} className={cn(focus === d.name && "outline-2 outline-[var(--ring)]")}>
                <td className="rounded-md bg-[var(--card)] px-2 py-1.5" style={{ boxShadow: `inset 3px 0 0 ${levelColor(d.max_level)}` }}>
                  <div className="font-semibold">{bn ? d.bn : d.name}</div>
                  <div className="text-[10px] text-[var(--muted-foreground)]">{d.division}</div>
                </td>
                {HAZARDS.map((h) => {
                  const c = d.hazards[h.id];
                  const lv = c?.level ?? 0;
                  return (
                    <td key={h.id} title={`${d.name} · ${h.en}: ${LEVELS[lv].en}${c?.reasons?.length ? "\n" + c.reasons.map((r) => `• ${r.source}: ${r.text}`).join("\n") : ""}\nBaseline exposure ${c?.exposure ?? 0}/3`}
                      className="mcell relative rounded-[4px] text-center" style={{ background: lv ? levelColor(lv) : "var(--muted)" }}>
                      {showExposure && !!c?.exposure && <i className="absolute right-1 bottom-1 rounded-full" style={{ width: 2 + c.exposure * 2, height: 2 + c.exposure * 2, background: lv ? "rgba(255,255,255,.75)" : h.color, opacity: lv ? 1 : 0.55 }} />}
                      {lv > 0 && <span className="font-mono text-[10.5px] font-bold" style={{ color: lv === 1 ? "#1a1a1a" : "#fff" }}>{lv}</span>}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
