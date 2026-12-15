-- Optional: PostGIS geometry and pgvector embeddings when the server provides them (Supabase does).
do $$
begin
  begin
    create extension if not exists postgis;
    alter table events add column if not exists geom geometry(Point,4326)
      generated always as (case when lat is null then null else st_setsrid(st_makepoint(lon,lat),4326) end) stored;
    alter table sites add column if not exists geom geometry(Point,4326)
      generated always as (st_setsrid(st_makepoint(lon,lat),4326)) stored;
    create index if not exists events_geom_idx on events using gist (geom);
  exception when others then raise notice 'PostGIS not available: %', sqlerrm;
  end;
  begin
    create extension if not exists vector;
    alter table sop_chunks add column if not exists embedding vector(1024);
    alter table intel_items add column if not exists embedding vector(1024);
  exception when others then raise notice 'pgvector not available: %', sqlerrm;
  end;
end $$;
