"use client";

/* Real cyclone tracks from the CCM cyclone database (19 storms, 1991 to 2024) on the house-style map.
   Static data, so it also works in Drill mode and without a backend. Death and evacuation figures are shown
   only for storms where a published source is cited. */

import { useEffect, useMemo, useRef, useState } from "react";
import type * as Leaflet from "leaflet";
import { Search, Wind } from "lucide-react";
import { cn } from "@/lib/utils";

type Observed = { deaths?: number; deathsNote?: string; evacuated?: number; evacuatedNote?: string; shelters?: number; source: string; sourceName: string };
type Cyclone = { id: string; name: string; date: string; landfall: string; maxWindKmh: number; track: [number, number][]; observed?: Observed };

const BAND = [
  { max: 62, label: "Depression", color: "#5B8DEF" },
  { max: 89, label: "Cyclonic storm", color: "#E8B923" },
  { max: 118, label: "Severe cyclonic storm", color: "#F08A24" },
  { max: 166, label: "Very severe cyclonic storm", color: "#E04B3A" },
  { max: Infinity, label: "Extremely severe or stronger", color: "#8E2BC1" },
];
const band = (w: number) => BAND.find((b) => w < b.max)!;
const fmt = (n: number) => n.toLocaleString("en-US");
const esc = (s: unknown) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

export function CycloneHistory() {
  const [data, setData] = useState<Cyclone[]>([]);
  const [sel, setSel] = useState<string>("amphan");
  const [q, setQ] = useState("");
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<Leaflet.Map | null>(null);
  const layer = useRef<Leaflet.LayerGroup | null>(null);
  const lib = useRef<typeof Leaflet | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    fetch("/data/ccm-tracks.json").then((r) => r.json()).then(setData).catch(() => setData([]));
  }, []);

  useEffect(() => {
    let dead = false;
    let ro: ResizeObserver | null = null;
    import("leaflet").then((L) => {
      if (dead || !el.current || map.current) return;
      lib.current = L;
      const m = L.map(el.current, { zoomControl: false, minZoom: 4, maxZoom: 10, zoomSnap: 0.25 });
      m.fitBounds([[7, 82], [27, 98]]);
      L.control.zoom({ position: "bottomright" }).addTo(m);
      m.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a> · by <a href="https://www.websoftbd.net">Web Soft BD</a>');
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>', maxZoom: 19, className: "tiles-muted",
      }).addTo(m);
      fetch("/data/bd-adm0.json").then((r) => r.json()).then((a0) => {
        if (!map.current) return;
        L.geoJSON(a0, { interactive: false, style: () => ({ color: "#2E3192", weight: 2, opacity: 0.9, fillColor: "#2E3192", fillOpacity: 0.05 }) }).addTo(map.current);
      });
      layer.current = L.layerGroup().addTo(m);
      map.current = m;
      ro = new ResizeObserver(() => m.invalidateSize());
      ro.observe(el.current);
      setReady(true);
    });
    return () => {
      dead = true;
      ro?.disconnect();
      map.current?.remove();
      map.current = null;
      setReady(false);
    };
  }, []);

  // draw tracks: others thin, selected thick with colour by landfall wind
  useEffect(() => {
    const g = layer.current;
    const L = lib.current;
    if (!ready || !g || !L || !data.length) return;
    g.clearLayers();
    const ordered = [...data].sort((a, b) => Number(a.id === sel) - Number(b.id === sel));
    for (const c of ordered) {
      const on = c.id === sel;
      const ll = c.track.map(([x, y]) => [y, x] as [number, number]);
      const color = band(c.maxWindKmh).color;
      const line = L.polyline(ll, { color: on ? color : "#8A94A6", weight: on ? 4 : 1.6, opacity: on ? 0.95 : 0.55 }).addTo(g);
      line.bindTooltip(`${esc(c.name)} · ${esc(c.date.slice(0, 4))} · ${c.maxWindKmh} km/h`, { sticky: true });
      line.on("click", () => setSel(c.id));
      if (on) {
        L.circleMarker(ll[0], { radius: 5, color: "#fff", weight: 2, fillColor: color, fillOpacity: 1 }).addTo(g).bindTooltip("Track start", { direction: "top" });
        L.circleMarker(ll[ll.length - 1], { radius: 6, color: "#fff", weight: 2, fillColor: "#141C24", fillOpacity: 1 }).addTo(g).bindTooltip("Track end", { direction: "top" });
        map.current?.fitBounds(L.latLngBounds(ll).pad(0.35), { maxZoom: 8, animate: true });
      }
    }
  }, [data, sel, ready]);

  const list = useMemo(() => {
    const t = q.trim().toLowerCase();
    return data.filter((c) => !t || c.name.toLowerCase().includes(t) || c.landfall.toLowerCase().includes(t) || c.date.includes(t));
  }, [data, q]);
  const cur = data.find((c) => c.id === sel);

  return (
    <div className="flex min-h-full flex-col bg-[var(--background)] text-[var(--foreground)]">
      <div className="national-hero border-b border-[var(--border)] px-5 pt-5 pb-4">
        <div className="text-[11px] font-bold tracking-[.14em] text-[var(--muted-foreground)] uppercase"><Wind className="mr-1 inline size-3.5" />Cyclone history · CCM database</div>
        <h1 className="font-display mt-1 text-[26px] leading-tight font-extrabold">19 real cyclone tracks, 1991 to 2024</h1>
        <p className="mt-1 max-w-3xl text-[12.5px] text-[var(--muted-foreground)]">Recorded tracks of storms that hit or came near Bangladesh, from the CCM cyclone database. Positions are shown without timestamps. Wind is the maximum recorded by that database. Deaths and evacuation numbers appear only where a published source is cited.</p>
      </div>
      <div className="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-[320px_1fr_340px]">
        <aside className="border-b border-[var(--border)] p-3 lg:border-r lg:border-b-0">
          <div className="relative mb-2">
            <Search className="absolute top-2.5 left-2.5 size-4 text-[var(--muted-foreground)]" />
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Name, year or landfall" className="w-full rounded-md border border-[var(--border)] bg-transparent py-2 pr-2 pl-8 text-[13px]" />
          </div>
          <div className="flex max-h-[520px] flex-col gap-1 overflow-y-auto">
            {list.map((c) => (
              <button key={c.id} onClick={() => setSel(c.id)} className={cn("flex items-center gap-2 rounded-md border px-2.5 py-2 text-left text-[13px] transition", c.id === sel ? "border-[var(--primary)] bg-[var(--muted)]" : "border-transparent hover:bg-[var(--muted)]")}>
                <span className="size-2.5 shrink-0 rounded-full" style={{ background: band(c.maxWindKmh).color }} />
                <span className="font-semibold">{c.name}</span>
                <span className="ml-auto text-[11px] text-[var(--muted-foreground)]">{c.date.slice(0, 4)} · {c.maxWindKmh} km/h</span>
              </button>
            ))}
          </div>
        </aside>
        <div className="relative min-h-[420px]"><div ref={el} className="absolute inset-0" /></div>
        <aside className="border-t border-[var(--border)] p-4 lg:border-t-0 lg:border-l">
          {cur ? (
            <div className="space-y-3 text-[13px]">
              <div>
                <div className="font-display text-xl font-extrabold">{cur.name}</div>
                <div className="text-[var(--muted-foreground)]">{new Date(cur.date).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })} · landfall near {cur.landfall}</div>
              </div>
              <div className="rounded-md border border-[var(--border)] p-2.5">
                <div className="text-[11px] font-bold tracking-wider text-[var(--muted-foreground)] uppercase">Maximum wind (CCM)</div>
                <div className="mt-0.5 text-lg font-bold" style={{ color: band(cur.maxWindKmh).color }}>{cur.maxWindKmh} km/h</div>
                <div className="text-[12px] text-[var(--muted-foreground)]">{band(cur.maxWindKmh).label}</div>
              </div>
              {cur.observed ? (
                <div className="space-y-1.5 rounded-md border border-[var(--border)] p-2.5">
                  <div className="text-[11px] font-bold tracking-wider text-[var(--muted-foreground)] uppercase">What happened (published)</div>
                  {cur.observed.deaths != null && <div><b>{fmt(cur.observed.deaths)}</b> deaths{cur.observed.deathsNote ? <span className="text-[var(--muted-foreground)]"> · {cur.observed.deathsNote}</span> : null}</div>}
                  {cur.observed.evacuated != null && <div><b>{fmt(cur.observed.evacuated)}</b> evacuated{cur.observed.evacuatedNote ? <span className="text-[var(--muted-foreground)]"> · {cur.observed.evacuatedNote}</span> : null}</div>}
                  {cur.observed.shelters != null && <div><b>{fmt(cur.observed.shelters)}</b> shelters used</div>}
                  <a className="text-[12px] underline" href={cur.observed.source} target="_blank" rel="noreferrer">{cur.observed.sourceName}</a>
                </div>
              ) : (
                <div className="text-[12px] text-[var(--muted-foreground)]">No sourced casualty figures loaded for this storm yet.</div>
              )}
              <div>
                <div className="mb-1 text-[11px] font-bold tracking-wider text-[var(--muted-foreground)] uppercase">Colour = maximum wind</div>
                {BAND.map((b) => <div key={b.label} className="flex items-center gap-2 text-[12px]"><span className="size-2.5 rounded-full" style={{ background: b.color }} />{b.label}</div>)}
              </div>
            </div>
          ) : <div className="text-[13px] text-[var(--muted-foreground)]">Loading tracks...</div>}
        </aside>
      </div>
    </div>
  );
}
