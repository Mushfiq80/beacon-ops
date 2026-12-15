-- Beacon Ops core schema. Portable Postgres (works on Supabase and plain Postgres 14+).
-- Geometry is stored as lat/lon columns; 003_extensions.sql adds PostGIS/pgvector when available.

create extension if not exists pgcrypto;

create table if not exists districts (
  name text primary key,
  division text not null,
  lat double precision not null,
  lon double precision not null,
  area_km2 int,
  population_est bigint                   -- approximate, BBS Census 2022 division totals spread by area
);

create table if not exists events (
  id text primary key,                     -- e.g. gdacs:TC:1001234, usgs:us7000abcd, drill:kestrel
  source text not null,                    -- gdacs | usgs | eonet | openmeteo | drill | manual
  source_id text,
  name text not null,
  hazard text not null check (hazard in ('cyclone','flood','heatwave','landslide','coldwave','earthquake','wildfire','storm','drought','volcano','other')),
  is_simulation boolean not null default false,
  status text not null default 'watch' check (status in ('watch','warning','active','recovery','closed')),
  severity int not null default 1 check (severity between 1 and 5),
  alert_level text,                        -- green | orange | red (GDACS) or derived
  country text,
  iso3 text,
  lat double precision,
  lon double precision,
  in_roi boolean not null default false,   -- inside/near the operating country
  distance_km double precision,            -- from the country centre
  magnitude double precision,
  magnitude_unit text,
  track jsonb not null default '[]',       -- [[lon,lat,"iso time"], ...]
  url text,
  summary text,
  started_at timestamptz,
  updated_at timestamptz not null default now(),
  raw jsonb
);
create index if not exists events_roi_idx on events (in_roi, updated_at desc);
create index if not exists events_hazard_idx on events (hazard);

create table if not exists weather_outlook (
  location text not null,
  date date not null,
  lat double precision,
  lon double precision,
  tmax double precision,
  tmin double precision,
  precip_mm double precision,
  wind_kmh double precision,
  flags text[] not null default '{}',      -- heatwave_mild | heatwave_severe | coldwave | heavy_rain | high_wind
  fetched_at timestamptz not null default now(),
  primary key (location, date)
);

create table if not exists sites (
  id text primary key,
  name text not null,
  site_type text not null,                 -- control_room | port | shelter_cluster | hospital | power
  district text references districts(name),
  lat double precision not null,
  lon double precision not null,
  status text not null default 'normal' check (status in ('normal','at_risk','secured','down','restored')),
  capacity int,
  is_reference boolean not null default true,  -- approximate reference location, not an official register
  notes text
);

create table if not exists sop_chunks (
  id text primary key,
  agency text not null,
  hazard text,
  phase text,
  site_type text,
  clause text not null,
  title text not null,
  content text not null,
  tsv tsvector generated always as (to_tsvector('english', coalesce(title,'') || ' ' || content)) stored
);
create index if not exists sop_tsv_idx on sop_chunks using gin (tsv);

create table if not exists tasks (
  id uuid primary key default gen_random_uuid(),
  event_id text references events(id) on delete cascade,
  site_id text references sites(id),
  title text not null,
  message_en text,
  message_bn text,
  channel text not null default 'sms',
  sop_clause text,
  reasoning text,
  status text not null default 'pending_approval' check (status in ('draft','pending_approval','sent','rejected','done')),
  drafted_by text not null default 'sop_planner',
  approved_by text,
  approved_at timestamptz,
  due_at timestamptz,
  created_at timestamptz not null default now(),
  unique (event_id, site_id, title)
);

create table if not exists field_reports (
  id uuid primary key default gen_random_uuid(),
  event_id text references events(id) on delete set null,
  channel text not null default 'web',
  reporter text,
  text_original text not null,
  lang text,
  lat double precision,
  lon double precision,
  district text,
  photo_url text,
  checks jsonb not null default '{}',      -- {relevant, duplicate, location, recent}: pass|fail|unsure
  hazard text,
  verdict text not null default 'pending' check (verdict in ('pending','verified','unsure','rejected')),
  confidence real,
  ai_note text,
  reviewed_by text,
  reviewed_at timestamptz,
  received_at timestamptz not null default now()
);

create table if not exists intel_items (
  id uuid primary key default gen_random_uuid(),
  source_type text not null,               -- agency | news | international | video | satellite
  source_name text not null,
  url text unique,
  title text not null,
  summary text,
  lang text default 'en',
  hazard text,
  districts text[] not null default '{}',
  event_id text references events(id) on delete set null,
  credibility real not null default 0.5,
  facts jsonb not null default '[]',       -- extracted [{metric, value, low, high, area, quote}]
  published_at timestamptz,
  fetched_at timestamptz not null default now(),
  content_hash text
);
create index if not exists intel_pub_idx on intel_items (published_at desc);

create table if not exists press_claims (
  id uuid primary key default gen_random_uuid(),
  claim_key text unique not null,          -- topic|metric|area
  topic text not null,                     -- event id or a hazard topic like "cyclone akvan"
  event_id text references events(id) on delete set null,
  metric text not null,                    -- deaths | injured | missing | displaced | in_shelters | houses_damaged | stranded | crops_ha
  area text not null,
  value double precision,
  value_low double precision,
  value_high double precision,
  status text not null default 'needs_review' check (status in ('ai_verified','conflict','needs_review','unsure','human_confirmed','rejected')),
  agreement real,
  n_sources int not null default 0,
  analysis text,
  confirmed_by text,
  confirmed_value double precision,
  confirmed_at timestamptz,
  updated_at timestamptz not null default now()
);

create table if not exists claim_sources (
  claim_id uuid references press_claims(id) on delete cascade,
  intel_id uuid references intel_items(id) on delete cascade,
  value double precision,
  quote text not null,
  weight real,
  primary key (claim_id, intel_id)
);

create table if not exists damage_forecasts (
  id uuid primary key default gen_random_uuid(),
  event_id text references events(id) on delete cascade,
  district text references districts(name),
  exposed_people bigint,
  displaced_low bigint, displaced_expected bigint, displaced_high bigint,
  houses_low bigint, houses_expected bigint, houses_high bigint,
  confidence real,
  model_version text not null,
  created_at timestamptz not null default now(),
  unique (event_id, district, model_version)
);

create table if not exists allocations (
  id uuid primary key default gen_random_uuid(),
  event_id text references events(id) on delete cascade,
  resource text not null,
  district text references districts(name),
  quantity int not null,
  reasoning text,
  status text not null default 'proposed' check (status in ('proposed','approved','rejected')),
  approved_by text,
  created_at timestamptz not null default now(),
  unique (event_id, resource, district)
);

create table if not exists press_releases (
  id uuid primary key default gen_random_uuid(),
  topic text not null,
  body_en text not null,
  body_bn text,
  claim_ids uuid[] not null default '{}',
  status text not null default 'draft' check (status in ('draft','approved','published')),
  approved_by text,
  created_at timestamptz not null default now()
);

create table if not exists agent_runs (
  id uuid primary key default gen_random_uuid(),
  agent_id text not null,
  trigger text not null default 'schedule',
  status text not null default 'running' check (status in ('running','ok','error','needs_approval')),
  summary text,
  items int not null default 0,
  tool_calls jsonb not null default '[]',
  model text,
  error text,
  started_at timestamptz not null default now(),
  finished_at timestamptz
);
create index if not exists agent_runs_idx on agent_runs (agent_id, started_at desc);

create table if not exists source_status (
  source_id text primary key,
  last_ok timestamptz,
  last_error text,
  last_error_at timestamptz,
  last_count int
);

create table if not exists audit_log (
  id bigint generated always as identity primary key,
  actor text not null,
  action text not null,
  entity text not null,
  entity_id text,
  details jsonb,
  at timestamptz not null default now()
);

-- Lock every table for the public Supabase REST API; the backend connects as the owner.
do $$
declare t text;
begin
  foreach t in array array['districts','events','weather_outlook','sites','sop_chunks','tasks','field_reports','intel_items',
    'press_claims','claim_sources','damage_forecasts','allocations','press_releases','agent_runs','source_status','audit_log']
  loop
    execute format('alter table %I enable row level security', t);
  end loop;
end $$;
