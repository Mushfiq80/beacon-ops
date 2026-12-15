"use client";

/* Leaflet map for live data: events (hazard-coloured pins sized by severity), cyclone tracks,
   damage-forecast circles, press claims and field reports. Same visual language as the ops map. */

import { useEffect, useRef, useState } from "react";
import * as L from "leaflet";
import { useTheme } from "next-themes";
import { cn } from "@/lib/utils";
import { HZ_VAR, METRIC_LABEL, nf, range, type LiveClaim, type LiveEvent, type LiveForecast, type LiveReport } from "@/lib/live";

const BD_BOUNDS: L.LatLngBoundsExpression = [[20.4, 87.9], [26.7, 92.8]];
const REGION_BOUNDS: L.LatLngBoundsExpression = [[15.5, 83], [28, 97]];
const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);
const css = (v: string) => (typeof window === "undefined" ? "#888" : getComputedStyle(document.documentElement).getPropertyValue(v).trim() || "#888");

let adm0: Promise<GeoJSON.FeatureCollection> | null = null;

export type LiveMapProps = {
  events?: LiveEvent[];
  forecasts?: LiveForecast[];
  claims?: LiveClaim[];
  reports?: LiveReport[];
  view?: "country" | "region" | "world";
  className?: string;
  onSelect?: (id: string) => void;
};

export default function LiveMap({ events = [], forecasts = [], claims = [], reports = [], view = "region", className, onSelect }: LiveMapProps) {
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const layer = useRef<L.LayerGroup | null>(null);
  const { resolvedTheme } = useTheme();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!el.current || map.current) return;
    const m = L.map(el.current, { zoomControl: false, worldCopyJump: true, minZoom: 2, maxZoom: 14, attributionControl: true, zoomSnap: 0.25 });
    L.control.zoom({ position: "bottomright" }).addTo(m);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      maxZoom: 19,
      className: "tiles-muted",
    }).addTo(m);
    (adm0 ??= fetch("/data/bd-adm0.json").then((r) => r.json())).then((g) => {
      L.geoJSON(g, { style: { color: css("--primary"), weight: 2, fillOpacity: 0.04, fillColor: css("--primary") }, interactive: false }).addTo(m);
    });
    layer.current = L.layerGroup().addTo(m);
    map.current = m;
    const t = setTimeout(() => setReady(true), 0);
    return () => {
      clearTimeout(t);
      m.remove();
      map.current = null;
    };
  }, []);

  useEffect(() => {
    const m = map.current;
    if (!m) return;
    const fit = () => {
      m.invalidateSize();
      if (view === "country") m.fitBounds(BD_BOUNDS);
      else if (view === "region") m.fitBounds(REGION_BOUNDS);
      else m.setView([18, 60], 2);
    };
    fit();
    const t = setTimeout(fit, 250);
    const ro = new ResizeObserver(() => m.invalidateSize());
    if (el.current) ro.observe(el.current);
    return () => {
      clearTimeout(t);
      ro.disconnect();
    };
  }, [view, ready]);

  useEffect(() => {
    const g = layer.current;
    if (!g || !ready) return;
    g.clearLayers();

    // damage forecasts: circles sized by expected displacement
    const maxD = Math.max(1, ...forecasts.map((f) => f.displaced_expected));
    for (const f of forecasts) {
      const r = 6000 + 38000 * Math.sqrt(f.displaced_expected / maxD);
      L.circle([f.lat, f.lon], { radius: r, color: css("--danger"), weight: 1, fillOpacity: 0.12, fillColor: css("--danger") })
        .bindTooltip(`<b>${esc(f.district)}</b><br/>Displaced ${range(f.displaced_low, f.displaced_high)}<br/><span style="opacity:.7">expected ${nf(f.displaced_expected)} · ${esc(f.model_version)}</span>`, { className: "dw-tip" })
        .addTo(g);
    }

    // events
    for (const e of events) {
      if (e.lat == null || e.lon == null) continue;
      const color = css(HZ_VAR[e.hazard] ?? "--hz-road");
      if (e.track?.length > 1) {
        L.polyline(e.track.map((p) => [p[1], p[0]] as L.LatLngTuple), { color, weight: 2.5, dashArray: "6 6", opacity: 0.9 }).addTo(g);
        for (const p of e.track) L.circleMarker([p[1], p[0]], { radius: 2.5, color, fillColor: color, fillOpacity: 1, weight: 0 }).addTo(g);
      }
      const size = 14 + e.severity * 4;
      const pulse = e.severity >= 3 || e.status === "warning";
      L.marker([e.lat, e.lon], {
        icon: L.divIcon({
          className: "",
          iconSize: [size, size],
          html: `<div class="mk" style="width:${size}px;height:${size}px;background:${color};color:${color}">${pulse ? '<span class="pulse"></span>' : ""}${e.is_simulation ? '<span class="drl">SIM</span>' : ""}</div>`,
        }),
        zIndexOffset: e.severity * 100,
      })
        .bindTooltip(`<b>${esc(e.name)}</b><br/>${e.hazard} · severity ${e.severity}/5 · ${esc(e.source)}${e.magnitude != null ? `<br/>${e.magnitude} ${esc(e.magnitude_unit ?? "")}` : ""}`, { className: "dw-tip" })
        .on("click", () => onSelect?.(e.id))
        .addTo(g);
    }

    // press claims
    for (const c of claims) {
      if (c.lat == null || c.lon == null) continue;
      const col = c.status === "human_confirmed" ? css("--success") : c.status === "conflict" ? css("--danger") : css("--warning");
      L.marker([c.lat, c.lon], { icon: L.divIcon({ className: "", iconSize: [16, 14], html: `<div class="trig-mk" style="border-bottom-color:${col}"></div>` }) })
        .bindTooltip(`<b>${esc(METRIC_LABEL[c.metric] ?? c.metric)} · ${esc(c.area)}</b><br/>${range(c.value_low, c.value_high)} · ${c.status.replace("_", " ")}`, { className: "dw-tip" })
        .on("click", () => onSelect?.(c.id))
        .addTo(g);
    }

    // field reports
    for (const r of reports) {
      if (r.lat == null || r.lon == null) continue;
      const col = r.verdict === "verified" ? css("--success") : r.verdict === "rejected" ? css("--muted-foreground") : css("--hz-flood");
      L.circleMarker([r.lat, r.lon], { radius: 6, color: "#fff", weight: 2, fillColor: col, fillOpacity: 1 })
        .bindTooltip(`<b>${esc(r.channel)}</b> · ${esc(r.verdict)}<br/>${esc(r.text_original.slice(0, 120))}`, { className: "dw-tip" })
        .on("click", () => onSelect?.(r.id))
        .addTo(g);
    }
  }, [events, forecasts, claims, reports, ready, resolvedTheme, onSelect]);

  return <div ref={el} className={cn("relative z-0 h-[420px] w-full overflow-hidden rounded-xl border", className)} />;
}
