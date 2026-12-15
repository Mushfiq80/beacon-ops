"use client";

/* Nationwide coverage: every district x every hazard (DDM all-hazards scope).
   Mirrors the backend catalogue in app/data/hazards.py and the /v1/national payload. */

import type { LucideIcon } from "lucide-react";
import {
  Activity, Building2, CloudLightning, CloudRain, Droplets, Flame, Layers, Mountain, Ship, Snowflake,
  Sprout, ThermometerSun, Tornado, Waves, Wind, Zap,
} from "lucide-react";

export type HazardId =
  | "cyclone" | "storm_surge" | "flood" | "flash_flood" | "waterlogging" | "river_erosion" | "landslide" | "lightning"
  | "nor_wester" | "heatwave" | "coldwave" | "drought" | "earthquake" | "fire" | "building_collapse" | "boat_capsize";

export type HazardDef = { id: HazardId; en: string; bn: string; color: string; group: "hydro-met" | "geo" | "human-induced"; icon: LucideIcon };

export const HAZARDS: HazardDef[] = [
  { id: "cyclone", en: "Cyclone", bn: "ঘূর্ণিঝড়", color: "#8D7CF6", group: "hydro-met", icon: Tornado },
  { id: "storm_surge", en: "Storm surge", bn: "জলোচ্ছ্বাস", color: "#5B6CF0", group: "hydro-met", icon: Waves },
  { id: "flood", en: "Riverine flood", bn: "বন্যা", color: "#3E8EF7", group: "hydro-met", icon: Droplets },
  { id: "flash_flood", en: "Flash flood", bn: "আকস্মিক বন্যা", color: "#2EA8F2", group: "hydro-met", icon: CloudRain },
  { id: "waterlogging", en: "Waterlogging", bn: "জলাবদ্ধতা", color: "#2EC4D6", group: "hydro-met", icon: Layers },
  { id: "river_erosion", en: "River erosion", bn: "নদীভাঙন", color: "#A3B83F", group: "hydro-met", icon: Waves },
  { id: "landslide", en: "Landslide", bn: "ভূমিধস", color: "#C98450", group: "geo", icon: Mountain },
  { id: "lightning", en: "Lightning", bn: "বজ্রপাত", color: "#F2C230", group: "hydro-met", icon: Zap },
  { id: "nor_wester", en: "Nor'wester", bn: "কালবৈশাখী", color: "#7FA0C8", group: "hydro-met", icon: CloudLightning },
  { id: "heatwave", en: "Heatwave", bn: "তাপপ্রবাহ", color: "#F08A24", group: "hydro-met", icon: ThermometerSun },
  { id: "coldwave", en: "Cold wave", bn: "শৈত্যপ্রবাহ", color: "#7FD3F0", group: "hydro-met", icon: Snowflake },
  { id: "drought", en: "Drought", bn: "খরা", color: "#D4A15A", group: "hydro-met", icon: Sprout },
  { id: "earthquake", en: "Earthquake", bn: "ভূমিকম্প", color: "#E0573A", group: "geo", icon: Activity },
  { id: "fire", en: "Fire", bn: "অগ্নিকাণ্ড", color: "#F2603F", group: "human-induced", icon: Flame },
  { id: "building_collapse", en: "Building collapse", bn: "ভবনধস", color: "#B07A6A", group: "human-induced", icon: Building2 },
  { id: "boat_capsize", en: "Boat capsize", bn: "নৌদুর্ঘটনা", color: "#D46BB8", group: "human-induced", icon: Ship },
];
export const HZ = Object.fromEntries(HAZARDS.map((h) => [h.id, h])) as Record<HazardId, HazardDef>;
export const WindIcon = Wind;

export const LEVELS = [
  { n: 0, en: "Normal", bn: "স্বাভাবিক", color: "#E3E8EE" },
  { n: 1, en: "Watch", bn: "নজরে", color: "#E2B714" },
  { n: 2, en: "Advisory", bn: "সতর্কতা", color: "#F08A24" },
  { n: 3, en: "Warning", bn: "বিপদ", color: "#E5484D" },
  { n: 4, en: "Severe", bn: "মহাবিপদ", color: "#B03AE0" },
] as const;
export const levelColor = (n: number) => LEVELS[Math.max(0, Math.min(4, n))].color;

export type Reason = { source: string; level: number; text: string };
export type Cell = { level: number; exposure: number; reasons: Reason[] };
export type Series = { time: string[]; rain: (number | null)[]; tmax: (number | null)[]; tmin: (number | null)[]; gust: (number | null)[] };
export type DistrictWeather = { tmax: number; tmin: number; rain_max_day: number; rain_3day: number; gust_max: number; cape_max: number; series: Series };

export type NatDistrict = {
  name: string;
  bn: string;
  division: string;
  lat: number;
  lon: number;
  population_est: number | null;
  hazards: Partial<Record<HazardId, Cell>>;
  max_level: number;
  top_hazard: HazardId | null;
  weather: DistrictWeather | null;
};

export type RiverPoint = {
  id: string;
  name: string;
  river: string;
  lat: number;
  lon: number;
  districts: string[];
  now_q: number | null;
  pmax: number | null;
  fmax: number | null;
  trend_pct: number | null;
  status: "alert" | "rising" | "steady" | "falling";
  series: { time: string[]; q: (number | null)[] };
  fetched_at: string;
};

export type National = {
  updated_at: string | null;
  districts: NatDistrict[];
  rivers: RiverPoint[];
  summary: { districts: number; severe: number; warning: number; advisory: number; watch: number; normal: number; rivers_rising: number };
};

export type DistrictDetail = NatDistrict & {
  area_km2: number | null;
  hazards: (Cell & { hazard: HazardId; updated_at: string })[];
  rivers: RiverPoint[];
  intel: { id: string; source_name: string; title: string; url: string; hazard: string | null; lang: string; published_at: string | null }[];
  sites: { id: string; name: string; site_type: string; status: string }[];
  tasks: { id: string; title: string; status: string; created_at: string }[];
};

/** Level of one district for a hazard filter ("all" = highest across hazards). */
export function levelOf(d: NatDistrict, hz: HazardId | "all"): number {
  return hz === "all" ? d.max_level : d.hazards[hz]?.level ?? 0;
}

export function topCells(d: NatDistrict, n = 3): [HazardId, Cell][] {
  return (Object.entries(d.hazards) as [HazardId, Cell][])
    .filter(([, c]) => c.level > 0)
    .sort((a, b) => b[1].level - a[1].level || b[1].exposure - a[1].exposure)
    .slice(0, n);
}
