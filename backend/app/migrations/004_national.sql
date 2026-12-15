-- Nationwide coverage: live hazard level for every district x hazard, district weather and river points.
create table if not exists district_hazard (
  district text not null references districts(name) on delete cascade,
  hazard text not null,
  level int not null default 0,              -- 0 normal, 1 watch, 2 advisory, 3 warning, 4 severe
  exposure int not null default 0,           -- indicative baseline 0-3 (not an official risk map)
  reasons jsonb not null default '[]',       -- [{source, text}]
  updated_at timestamptz not null default now(),
  primary key (district, hazard)
);
create index if not exists district_hazard_level on district_hazard(level desc);

create table if not exists district_weather (
  district text primary key references districts(name) on delete cascade,
  rain_max_day double precision, rain_3day double precision, rain_past30 double precision,
  tmax double precision, tmin double precision, feels_max double precision,
  gust_max double precision, cape_max double precision,
  series jsonb not null default '{}',
  fetched_at timestamptz not null default now()
);

create table if not exists river_points (
  id text primary key,
  name text not null, river text not null,
  lat double precision not null, lon double precision not null,
  districts text[] not null default '{}',
  now_q double precision, pmax double precision, fmax double precision, trend_pct double precision,
  status text not null default 'steady',     -- alert | rising | steady | falling
  series jsonb not null default '{}',
  fetched_at timestamptz not null default now()
);

alter table district_hazard enable row level security;
alter table district_weather enable row level security;
alter table river_points enable row level security;
