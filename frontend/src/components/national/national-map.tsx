"use client";

/* National situation map in the Web Soft BD disaster-map house style (Durjog Watch look):
   free OSM tiles made dark with a CSS filter, a world spotlight mask that cuts Bangladesh out,
   a glowing border, dashed divisions with labels, a 64-district choropleth by live level,
   river points, hazard events and optional NASA GIBS satellite overlays. No keyed basemap. */

import { useEffect, useRef, useState } from "react";
import * as L from "leaflet";
import type { LiveEvent } from "@/lib/live";
import { HZ, levelColor, levelOf, LEVELS, topCells, type HazardId, type NatDistrict, type RiverPoint } from "@/lib/national";

const BD_BOUNDS: L.LatLngBoundsExpression = [[20.55, 88.0], [26.65, 92.7]];
const esc = (s: unknown) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);
const geo: Record<string, Promise<GeoJSON.FeatureCollection>> = {};
const load = (n: string) => (geo[n] ??= fetch(`/data/${n}.json`).then((r) => r.json()));

export type Overlay = "none" | "ir" | "rain" | "flood" | "truecolor" | "night";
export type GibsMeta = Record<string, { time: string; tms: string; ext: string }>;
export const OVERLAY_ID: Record<Exclude<Overlay, "none">, string> = {
  ir: "Himawari_AHI_Band13_Clean_Infrared",
  rain: "IMERG_Precipitation_Rate_30min",
  flood: "VIIRS_Combined_Flood_3-Day",
  truecolor: "VIIRS_SNPP_CorrectedReflectance_TrueColor",
  night: "VIIRS_SNPP_DayNightBand",
};
const yday = () => new Date(Date.now() - 864e5).toISOString().slice(0, 10);
function gibsLayer(o: Exclude<Overlay, "none">, meta: GibsMeta) {
  const id = OVERLAY_ID[o];
  const m = meta[id] ?? { time: o === "truecolor" || o === "night" ? yday() : "default", tms: "GoogleMapsCompatible_Level9", ext: o === "truecolor" ? "jpg" : "png" };
  const maxN = Number(m.tms.match(/Level(\d+)/)?.[1] ?? 9);
  return L.tileLayer(`https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/${id}/default/${m.time}/${m.tms}/{z}/{y}/{x}.${m.ext}`, {
    pane: "gibs", maxNativeZoom: maxN, maxZoom: 16, opacity: o === "truecolor" ? 1 : 0.78,
    attribution: 'Satellite: <a href="https://earthdata.nasa.gov/gibs">NASA GIBS</a>',
  });
}

type Props = {
  districts: NatDistrict[];
  rivers: RiverPoint[];
  events: LiveEvent[];
  hazard: HazardId | "all";
  selected: string | null;
  onSelect: (name: string) => void;
  layers: { rivers: boolean; events: boolean; labels: boolean };
  overlay: Overlay;
  gibsMeta?: GibsMeta;
  className?: string;
};

export default function NationalMap({ districts, rivers, events, hazard, selected, onSelect, layers, overlay, gibsMeta = {}, className }: Props) {
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const choro = useRef<L.GeoJSON | null>(null);
  const markers = useRef<L.LayerGroup | null>(null);
  const labels = useRef<L.LayerGroup | null>(null);
  const sat = useRef<L.TileLayer | null>(null);
  const [geoReady, setGeoReady] = useState(false);
  const stateRef = useRef({ districts, hazard, selected, onSelect });
  stateRef.current = { districts, hazard, selected, onSelect };

  // create once
  useEffect(() => {
    if (!el.current || map.current) return;
    const m = L.map(el.current, { zoomControl: false, minZoom: 5, maxZoom: 13, zoomSnap: 0.25, attributionControl: true });
    m.fitBounds(BD_BOUNDS);
    L.control.zoom({ position: "bottomright" }).addTo(m);
    m.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a> · by <a href="https://www.websoftbd.net">Web Soft BD</a>');
    m.createPane("gibs").style.zIndex = "250";
    m.createPane("choro").style.zIndex = "330";
    m.createPane("mask").style.zIndex = "360";
    m.createPane("border").style.zIndex = "370";
    m.getPane("mask")!.style.pointerEvents = "none";
    m.getPane("border")!.style.pointerEvents = "none";
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>', maxZoom: 19, className: "tiles-muted",
    }).addTo(m);
    markers.current = L.layerGroup().addTo(m);
    labels.current = L.layerGroup().addTo(m);
    map.current = m;

    Promise.all([load("bd-adm0"), load("bd-adm1"), load("bd-adm2")]).then(([a0, a1, a2]) => {
      if (!map.current) return;
      const holes: L.LatLngExpression[][] = [];
      for (const f of a0.features) {
        const g = f.geometry as GeoJSON.Polygon | GeoJSON.MultiPolygon;
        const polys = g.type === "Polygon" ? [g.coordinates] : g.coordinates;
        for (const p of polys) holes.push(p[0].map(([x, y]) => [y, x] as [number, number]));
      }
      L.polygon([[[-89, -360], [-89, 360], [89, 360], [89, -360]], ...holes], {
        pane: "mask", stroke: false, fillColor: "#1A2230", fillOpacity: 0.32, interactive: false,
      }).addTo(m);
      L.geoJSON(a0, { pane: "border", interactive: false, style: () => ({ color: "#2E3192", weight: 8, opacity: 0.14, fill: false }) }).addTo(m);
      L.geoJSON(a0, { pane: "border", interactive: false, style: () => ({ color: "#2E3192", weight: 2.2, opacity: 0.95, fill: false }) }).addTo(m);
      L.geoJSON(a1, { pane: "border", interactive: false, style: () => ({ color: "#2E3192", weight: 1.1, opacity: 0.5, dashArray: "4 4", fill: false }) }).addTo(m);
      for (const f of a1.features) {
        const c = L.geoJSON(f).getBounds().getCenter();
        L.marker(c, { interactive: false, pane: "border", icon: L.divIcon({ className: "", html: `<div class="div-label">${esc(f.properties?.name === "Chittagong" ? "Chattogram" : f.properties?.name === "Barisal" ? "Barishal" : f.properties?.name)}</div>` }) }).addTo(m);
      }
      choro.current = L.geoJSON(a2, {
        pane: "choro",
        style: () => ({ color: "#2E3192", weight: 0.6, opacity: 0.35, fillOpacity: 0 }),
        onEachFeature: (f, layer) => {
          const name = f.properties?.name as string;
          layer.on("click", () => stateRef.current.onSelect(name));
          layer.on("mouseover", (e) => (e.target as L.Path).setStyle({ weight: 2, opacity: 1 }));
          layer.on("mouseout", () => paint());
          (layer as L.Path).bindTooltip(() => tip(name), { className: "dw-tip", sticky: true, direction: "top", offset: [0, -6] });
        },
      }).addTo(m);
      setGeoReady(true);
    });
    let fitted = false;
    const ro = new ResizeObserver(() => {
      m.invalidateSize();
      if (!fitted && el.current && el.current.clientHeight > 100) {
        fitted = true;
        m.fitBounds(BD_BOUNDS, { paddingTopLeft: [10, 70], paddingBottomRight: [10, 10] });
      }
    });
    ro.observe(el.current);
    return () => {
      ro.disconnect();
      m.remove();
      map.current = null;
    };
  }, []);

  function tip(name: string) {
    const { districts: ds, hazard: hz } = stateRef.current;
    const d = ds.find((x) => x.name === name);
    if (!d) return `<b>${esc(name)}</b>`;
    const lv = levelOf(d, hz);
    const rows = (hz === "all" ? topCells(d, 3) : d.hazards[hz] ? [[hz, d.hazards[hz]!] as const] : [])
      .map(([h, c]) => `<div class="tt-row"><span class="tt-dot" style="background:${levelColor(c.level)}"></span>${esc(HZ[h as HazardId].en)} · <b>${LEVELS[c.level].en}</b></div>`)
      .join("");
    const w = d.weather ? `<div class="tt-w">${d.weather.tmax?.toFixed(0)}° / ${d.weather.tmin?.toFixed(0)}° · ${d.weather.rain_3day?.toFixed(0)} mm 3-day · gust ${d.weather.gust_max?.toFixed(0)} km/h</div>` : "";
    return `<div class="tt"><div class="tt-h"><b>${esc(d.name)}</b> <span class="bn">${esc(d.bn)}</span><span class="tt-lv" style="background:${levelColor(lv)}">${LEVELS[lv].en}</span></div>${rows || '<div class="tt-row muted">No live signal</div>'}${w}</div>`;
  }

  function paint() {
    const { districts: ds, hazard: hz, selected: sel } = stateRef.current;
    const by = new Map(ds.map((d) => [d.name, d]));
    choro.current?.setStyle((f) => {
      const name = f?.properties?.name as string;
      const d = by.get(name);
      const lv = d ? levelOf(d, hz) : 0;
      const isSel = name === sel;
      return {
        color: isSel ? "#141C24" : "#2E3192", weight: isSel ? 2.8 : 0.6, opacity: isSel ? 1 : 0.35,
        fillColor: lv ? levelColor(lv) : "#2E3192", fillOpacity: lv ? 0.22 + lv * 0.12 : isSel ? 0.1 : 0.02,
      };
    });
  }

  useEffect(() => {
    if (geoReady) paint();
  }, [geoReady, districts, hazard, selected]);

  // district level badges + rivers + events
  useEffect(() => {
    const m = map.current, g = markers.current, lb = labels.current;
    if (!m || !g || !lb) return;
    g.clearLayers();
    lb.clearLayers();
    if (layers.labels) {
      for (const d of districts) {
        const lv = levelOf(d, hazard);
        if (lv < 3) continue;
        const h = hazard === "all" ? d.top_hazard : hazard;
        lb.addLayer(L.marker([d.lat, d.lon], { interactive: false, icon: L.divIcon({ className: "", iconAnchor: [0, 0],
          html: `<div class="lv-badge l${lv}">${esc(d.name)}${h ? ` · ${esc(HZ[h].en)}` : ""}</div>` }) }));
      }
    }
    if (layers.rivers) {
      for (const s of rivers) {
        const arrow = s.status === "alert" || s.status === "rising" ? "▲" : s.status === "falling" ? "▼" : "■";
        g.addLayer(L.marker([s.lat, s.lon], { icon: L.divIcon({ className: "", iconAnchor: [0, 10],
          html: `<div class="river-mk ${s.status}">${arrow} ${esc(s.river)} ${s.trend_pct != null ? (s.trend_pct > 0 ? "+" : "") + s.trend_pct.toFixed(0) + "%" : ""}</div>` }) })
          .bindTooltip(`<b>${esc(s.river)} at ${esc(s.name)}</b><br>${Math.round(s.now_q ?? 0).toLocaleString()} m³/s · ${esc(s.status)}<br><span class="muted">GloFAS model, not FFWC gauges</span>`, { className: "dw-tip" }));
      }
    }
    if (layers.events) {
      for (const e of events) {
        if (e.lat == null || e.lon == null || e.is_simulation) continue;
        const col = e.hazard === "earthquake" ? "#E0573A" : e.hazard === "cyclone" ? "#8D7CF6" : e.hazard === "flood" ? "#3E8EF7" : "#F2C230";
        const sz = 14 + e.severity * 3;
        g.addLayer(L.marker([e.lat, e.lon], { icon: L.divIcon({ className: "", iconSize: [sz, sz], iconAnchor: [sz / 2, sz / 2],
          html: `<div class="ev-pulse" style="--c:${col};width:${sz}px;height:${sz}px"></div>` }) })
          .bindTooltip(`<b>${esc(e.name)}</b><br>${esc(e.source.toUpperCase())} · severity ${e.severity}/5${e.distance_km != null ? ` · ${Math.round(e.distance_km)} km` : ""}`, { className: "dw-tip" }));
        if (e.track?.length > 1) g.addLayer(L.polyline(e.track.map((p) => [p[0], p[1]] as [number, number]), { color: col, weight: 2, dashArray: "6 5", opacity: 0.8 }));
      }
    }
  }, [districts, rivers, events, hazard, layers]);

  // satellite overlay
  useEffect(() => {
    const m = map.current;
    if (!m) return;
    sat.current?.remove();
    sat.current = overlay === "none" ? null : gibsLayer(overlay, gibsMeta).addTo(m);
  }, [overlay, gibsMeta]);

  // fly to selection
  useEffect(() => {
    const m = map.current;
    const d = districts.find((x) => x.name === selected);
    if (m && d) m.flyTo([d.lat, d.lon], Math.max(m.getZoom(), 8), { duration: 0.6 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected]);

  return <div ref={el} className={className} />;
}
