"use client";

import dynamic from "next/dynamic";
import { useMemo, useState } from "react";
import { Bot, Check, FileText, Loader2, Play, Send, ShieldCheck, Sparkles, Truck, User, X } from "lucide-react";
import { cn } from "@/lib/utils";
import {
  ago, apiPost, METRIC_LABEL, nf, range, useApi,
  type LiveAgent, type LiveAllocation, type LiveClaim, type LiveEvent, type LiveForecast, type LiveIntel, type LiveReport, type LiveRun, type LiveTask,
} from "@/lib/live";
import { useBeacon } from "@/lib/store";
import { act, HazardChip, LiveHero, State, StatTile, StatusPill, useOfficer, Warn } from "@/components/live/kit";
import { SourceLink } from "@/components/live/live-watch";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";

const LiveMap = dynamic(() => import("@/components/live/live-map"), { ssr: false, loading: () => <div className="bg-muted h-[380px] animate-pulse rounded-xl" /> });

function OfficerBadge({ officer, onChange }: { officer: string; onChange: () => void }) {
  return (
    <button onClick={onChange} className="flex items-center gap-1.5 rounded-full border bg-card/80 px-3 py-1 text-xs backdrop-blur hover:border-primary/40">
      <User className="size-3.5 text-primary" /> {officer ? <>Signed as <b>{officer}</b></> : "Set officer name"}
    </button>
  );
}

/* ============================== PREPARE: dispatch approvals ============================== */
export function LivePrepare() {
  const lang = useBeacon((s) => s.lang);
  const [tab, setTab] = useState("pending_approval");
  const tasks = useApi<LiveTask[]>(`/v1/tasks?status=${tab}`, 30_000);
  const { officer, withOfficer, dialog, setOfficer } = useOfficer();
  const decide = (id: string, action: "approve" | "reject") =>
    withOfficer(async (name) => {
      await act(apiPost(`/v1/tasks/${id}/${action}`, { reviewer: name }), action === "approve" ? "Approved and queued for sending" : "Rejected");
      tasks.reload();
    });
  return (
    <div className="flex flex-col gap-5 p-4 md:p-6">
      {dialog}
      <LiveHero kicker="Prepare · SOP Planner + Dispatch" title={lang === "bn" ? "অনুমোদনের অপেক্ষায় থাকা কাজ" : "Tasks drafted by AI, waiting for a named officer"}
        subtitle="The SOP Planner finds sites inside each event's impact radius, retrieves the matching SOP clause and drafts a Bangla + English message. Nothing is sent until you approve it."
        right={<OfficerBadge officer={officer} onChange={() => setOfficer("")} />} />
      <Tabs value={tab} onValueChange={setTab}>
        <TabsList><TabsTrigger value="pending_approval">Awaiting approval</TabsTrigger><TabsTrigger value="sent">Approved</TabsTrigger><TabsTrigger value="rejected">Rejected</TabsTrigger></TabsList>
      </Tabs>
      <State loading={tasks.loading} error={tasks.error} empty={!tasks.data?.length && "No tasks in this list."}>
        <div className="grid gap-3 lg:grid-cols-2">
          {(tasks.data ?? []).map((t) => (
            <Card key={t.id} className="transition hover:shadow-md">
              <CardContent className="flex flex-col gap-2.5 p-4">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-sm font-semibold">{t.title}</div>
                    <div className="text-muted-foreground text-xs">{t.district} · SOP {t.sop_clause} · {t.channel.toUpperCase()} · drafted {ago(t.created_at)}</div>
                  </div>
                  <StatusPill s={t.status} />
                </div>
                <div className="bg-muted/60 rounded-lg p-2.5 text-[13px] leading-relaxed bn">{t.message_bn}</div>
                <div className="text-muted-foreground text-xs leading-relaxed">{t.message_en}</div>
                <div className="flex items-start gap-1.5 text-[11px] text-primary"><Sparkles className="mt-0.5 size-3" /> {t.reasoning}</div>
                {t.status === "pending_approval" ? (
                  <div className="flex gap-2">
                    <Button size="sm" onClick={() => decide(t.id, "approve")}><Check className="size-4" /> Approve & send</Button>
                    <Button size="sm" variant="outline" onClick={() => decide(t.id, "reject")}><X className="size-4" /> Reject</Button>
                  </div>
                ) : (
                  <div className="text-muted-foreground text-xs">by <b>{t.approved_by}</b> · {ago(t.approved_at)}{t.status === "sent" && " · delivery queued (no SMS gateway connected yet)"}</div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      </State>
    </div>
  );
}

/* ============================== RESPOND: evidence board ============================== */
export function LiveRespond() {
  const reports = useApi<LiveReport[]>("/v1/reports", 30_000);
  const { officer, withOfficer, dialog, setOfficer } = useOfficer();
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const review = (id: string, verdict: string) =>
    withOfficer(async (name) => {
      await act(apiPost(`/v1/reports/${id}/review`, { reviewer: name, verdict }), `Marked ${verdict}`);
      reports.reload();
    });
  const submit = async () => {
    setBusy(true);
    await act(apiPost("/v1/reports", { text, channel: "web" }), "Report received; the Evidence Verifier will check it");
    setText("");
    setBusy(false);
    reports.reload();
  };
  const CHECKS = ["relevant", "duplicate", "location", "recent"];
  return (
    <div className="flex flex-col gap-5 p-4 md:p-6">
      {dialog}
      <LiveHero kicker="Respond · Evidence Verifier" title="Evidence board: every ground report checked, a person decides"
        subtitle="Checks for relevance, duplicates, location and recency in Bangla or English. The AI suggestion is advice; your verdict is the record."
        right={<OfficerBadge officer={officer} onChange={() => setOfficer("")} />} />
      <div className="grid gap-5 xl:grid-cols-[1fr_420px]">
        <div className="flex flex-col gap-3">
          <State loading={reports.loading} error={reports.error} empty={!reports.data?.length && "No field reports yet."}>
            {(reports.data ?? []).map((r) => (
              <Card key={r.id}>
                <CardContent className="flex flex-col gap-2 p-4">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5 text-xs">
                      <Badge variant="outline" className="capitalize">{r.channel.replace("_", " ")}</Badge>
                      {r.hazard && <HazardChip hazard={r.hazard} />}
                      {r.district && <span className="text-muted-foreground">{r.district}</span>}
                      <span className="text-muted-foreground">· {ago(r.received_at)}</span>
                      {r.event_id?.startsWith("drill:") && <span className="demotag">Simulation</span>}
                    </div>
                    <StatusPill s={r.verdict} />
                  </div>
                  <div className="text-sm">{r.text_original}</div>
                  <div className="flex flex-wrap gap-1.5">
                    {CHECKS.map((k) => {
                      const v = r.checks?.[k];
                      return v ? (
                        <span key={k} className={cn("rounded-full px-2 py-0.5 text-[11px] font-medium", v === "pass" ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300" : v === "fail" ? "bg-red-500/15 text-red-600" : "bg-amber-500/15 text-amber-700")}>
                          {k} · {v}
                        </span>
                      ) : null;
                    })}
                  </div>
                  {r.ai_note && <div className="flex items-start gap-1.5 text-xs text-primary"><Sparkles className="mt-0.5 size-3" /> {r.ai_note}</div>}
                  {r.verdict === "pending" ? (
                    <div className="flex gap-2">
                      <Button size="sm" onClick={() => review(r.id, "verified")}><Check className="size-4" /> Verify</Button>
                      <Button size="sm" variant="outline" onClick={() => review(r.id, "unsure")}>Unsure</Button>
                      <Button size="sm" variant="ghost" onClick={() => review(r.id, "rejected")}><X className="size-4" /> Reject</Button>
                    </div>
                  ) : (
                    <div className="text-muted-foreground text-xs">Reviewed by <b>{r.reviewed_by}</b></div>
                  )}
                </CardContent>
              </Card>
            ))}
          </State>
        </div>
        <div className="flex flex-col gap-4">
          <Card className="overflow-hidden"><CardContent className="p-2"><LiveMap reports={reports.data ?? []} view="country" className="h-[340px]" /></CardContent></Card>
          <Card>
            <CardHeader className="pb-2"><CardTitle className="text-sm">Submit a field report</CardTitle></CardHeader>
            <CardContent className="flex flex-col gap-2">
              <Textarea rows={4} value={text} onChange={(e) => setText(e.target.value)} placeholder="বাংলা বা English: what, where, how many. e.g. ভোলার চরফ্যাশনে বাঁধ ভেঙে ২০০ পরিবার পানিবন্দি" />
              <Button disabled={text.trim().length < 5 || busy} onClick={submit}>{busy ? <Loader2 className="size-4 animate-spin" /> : <Send className="size-4" />} Send to Evidence Verifier</Button>
              <div className="text-muted-foreground text-[11px]">WhatsApp, SMS and voice channels feed the same queue once their gateways are connected.</div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

/* ============================== RECOVER: forecasts + allocation ============================== */
export function LiveRecover() {
  const events = useApi<LiveEvent[]>("/v1/events?scope=country", 120_000);
  const evs = (events.data ?? []).filter((e) => ["cyclone", "flood", "earthquake", "landslide"].includes(e.hazard) && e.severity >= 2);
  const [sel, setSel] = useState<string | null>(null);
  const eid = sel ?? evs[0]?.id ?? null;
  const fc = useApi<LiveForecast[]>(eid ? `/v1/forecasts?event_id=${encodeURIComponent(eid)}` : null, 300_000);
  const al = useApi<LiveAllocation[]>(eid ? `/v1/allocations?event_id=${encodeURIComponent(eid)}` : null, 120_000);
  const { officer, withOfficer, dialog, setOfficer } = useOfficer();
  const tot = useMemo(() => (fc.data ?? []).reduce((a, f) => ({ lo: a.lo + f.displaced_low, ex: a.ex + f.displaced_expected, hi: a.hi + f.displaced_high, h: a.h + f.houses_expected }), { lo: 0, ex: 0, hi: 0, h: 0 }), [fc.data]);
  const decide = (id: string, action: "approve" | "reject") =>
    withOfficer(async (name) => {
      await act(apiPost(`/v1/allocations/${id}/${action}`, { reviewer: name }), action === "approve" ? "Allocation approved" : "Allocation rejected");
      al.reload();
    });
  const ev = evs.find((e) => e.id === eid);
  return (
    <div className="flex flex-col gap-5 p-4 md:p-6">
      {dialog}
      <LiveHero kicker="Recover · Damage Forecaster + Response Optimizer" title="Damage as ranges, never a single guess"
        subtitle="Open Cat Model v1: district exposure × distance decay × hazard-severity rates. The optimizer proposes boats, relief packs, medical teams and water tankers; you approve each line."
        right={<OfficerBadge officer={officer} onChange={() => setOfficer("")} />}>
        <div className="flex flex-wrap gap-2">
          {evs.map((e) => (
            <button key={e.id} onClick={() => setSel(e.id)} className={cn("rounded-full border px-3 py-1 text-xs transition", e.id === eid ? "border-primary bg-primary text-primary-foreground" : "bg-card hover:border-primary/40")}>
              {e.name}
            </button>
          ))}
          {!evs.length && !events.loading && <span className="text-muted-foreground text-sm">No cyclone, flood, earthquake or landslide event near the country now. Switch to Drill to train.</span>}
        </div>
      </LiveHero>
      {eid && (
        <>
          {ev?.is_simulation && <Warn>This is the training drill. All figures are synthetic.</Warn>}
          <div className="grid grid-cols-2 gap-2.5 md:grid-cols-4">
            <StatTile label="Displaced (range)" value={range(tot.lo, tot.hi)} sub={`expected ${nf(tot.ex)}`} tone="danger" />
            <StatTile label="Houses damaged" value={nf(tot.h)} sub="expected" tone="warning" />
            <StatTile label="Districts in range" value={nf(fc.data?.length ?? 0)} tone="info" />
            <StatTile label="Allocations" value={nf(al.data?.length ?? 0)} sub={`${(al.data ?? []).filter((a) => a.status === "approved").length} approved`} tone="success" />
          </div>
          <div className="grid gap-5 xl:grid-cols-2">
            <Card className="overflow-hidden"><CardContent className="p-2"><LiveMap events={ev ? [ev] : []} forecasts={fc.data ?? []} view="country" className="h-[420px]" /></CardContent></Card>
            <Card>
              <CardHeader className="pb-2"><CardTitle className="text-sm">District forecast</CardTitle></CardHeader>
              <CardContent className="max-h-[420px] overflow-y-auto">
                <State loading={fc.loading} error={fc.error} empty={!fc.data?.length && "No forecast yet for this event."}>
                  <table className="w-full text-sm">
                    <thead className="text-muted-foreground text-left text-xs"><tr><th className="py-1">District</th><th>Displaced</th><th>Houses</th><th>Conf.</th></tr></thead>
                    <tbody>
                      {(fc.data ?? []).map((f) => (
                        <tr key={f.id} className="border-t">
                          <td className="py-1.5 font-medium">{f.district}</td>
                          <td>
                            <div className="font-mono text-xs tabular-nums">{range(f.displaced_low, f.displaced_high)}</div>
                            <div className="bg-muted mt-1 h-1.5 w-full max-w-40 overflow-hidden rounded-full"><div className="h-full rounded-full bg-gradient-to-r from-amber-400 to-red-500" style={{ width: `${Math.min(100, (100 * f.displaced_expected) / Math.max(1, fc.data![0].displaced_expected))}%` }} /></div>
                          </td>
                          <td className="font-mono text-xs tabular-nums">{range(f.houses_low, f.houses_high)}</td>
                          <td className="text-xs">{Math.round(f.confidence * 100)}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </State>
              </CardContent>
            </Card>
          </div>
          <Card>
            <CardHeader className="pb-2"><CardTitle className="flex items-center gap-2 text-sm"><Truck className="size-4 text-primary" /> Proposed allocations</CardTitle></CardHeader>
            <CardContent>
              <State loading={al.loading} error={al.error} empty={!al.data?.length && "No allocations proposed."}>
                <div className="grid gap-2 md:grid-cols-2 xl:grid-cols-3">
                  {(al.data ?? []).map((a) => (
                    <div key={a.id} className="flex flex-col gap-1.5 rounded-lg border p-3">
                      <div className="flex items-center justify-between">
                        <div className="text-sm font-semibold capitalize">{a.quantity.toLocaleString()} × {a.resource.replace(/_/g, " ")}</div>
                        <StatusPill s={a.status} />
                      </div>
                      <div className="text-xs font-medium">{a.district}</div>
                      <div className="text-muted-foreground text-[11px]">{a.reasoning}</div>
                      {a.status === "proposed" && (
                        <div className="flex gap-1.5">
                          <Button size="sm" variant="outline" onClick={() => decide(a.id, "approve")}><Check className="size-3.5" /> Approve</Button>
                          <Button size="sm" variant="ghost" onClick={() => decide(a.id, "reject")}><X className="size-3.5" /></Button>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </State>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

/* ============================== INTEL feed ============================== */
const TYPES = [["", "All"], ["news", "News"], ["international", "International"], ["video", "Video"], ["satellite", "Satellite"], ["camera", "Cameras"]] as const;
export function LiveIntel() {
  const [type, setType] = useState("");
  const [q, setQ] = useState("");
  const intel = useApi<LiveIntel[]>(`/v1/intel?limit=120${type ? `&source_type=${type}` : ""}${q.length > 2 ? `&q=${encodeURIComponent(q)}` : ""}`, 120_000);
  return (
    <div className="flex flex-col gap-5 p-4 md:p-6">
      <LiveHero kicker="Intel · Intel Harvester" title="What agencies, media and satellites are saying"
        subtitle="Bangla and English news, international reports, video and satellite views. Each item keeps the exact sentence every figure came from." />
      <div className="flex flex-wrap items-center gap-2">
        {TYPES.map(([v, l]) => (
          <button key={v} onClick={() => setType(v)} className={cn("rounded-full border px-3 py-1 text-xs font-medium transition", type === v ? "border-primary bg-primary text-primary-foreground" : "bg-card hover:border-primary/40")}>{l}</button>
        ))}
        <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search…" className="ml-auto h-8 w-56" />
      </div>
      <State loading={intel.loading} error={intel.error} empty={!intel.data?.length && "No items yet. The Intel Harvester runs every 30 minutes."}>
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {(intel.data ?? []).map((i) => (
            <Card key={i.id} className="group transition hover:-translate-y-0.5 hover:shadow-md">
              <CardContent className="flex h-full flex-col gap-2 p-4">
                <div className="flex items-center justify-between gap-2 text-[11px]">
                  <span className="text-muted-foreground truncate font-semibold uppercase">{i.source_name}</span>
                  <span className="text-muted-foreground shrink-0">{ago(i.published_at ?? i.fetched_at)}</span>
                </div>
                <a href={i.url} target="_blank" rel="noreferrer" className={cn("text-[15px] leading-snug font-semibold group-hover:text-primary", i.lang === "bn" && "bn")}>{i.title}</a>
                {i.summary && <p className={cn("text-muted-foreground line-clamp-3 text-xs", i.lang === "bn" && "bn")}>{i.summary}</p>}
                <div className="mt-auto flex flex-wrap items-center gap-1.5 pt-1">
                  {i.hazard && <HazardChip hazard={i.hazard} />}
                  {i.districts.slice(0, 3).map((d) => <Badge key={d} variant="outline" className="text-[10px]">{d}</Badge>)}
                  <Badge variant="secondary" className="text-[10px]">cred {Math.round(i.credibility * 100)}%</Badge>
                </div>
                {i.facts.length > 0 && (
                  <div className="flex flex-col gap-1 rounded-lg bg-primary/5 p-2">
                    {i.facts.slice(0, 3).map((f, k) => (
                      <div key={k} className="text-xs"><b>{METRIC_LABEL[f.metric] ?? f.metric}: {range(f.low, f.high)}</b>{f.area && ` · ${f.area}`}<div className="text-muted-foreground line-clamp-1 italic">“{f.quote}”</div></div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      </State>
    </div>
  );
}

/* ============================== PRESS verification ============================== */
export function LivePress() {
  const claims = useApi<LiveClaim[]>("/v1/claims", 60_000);
  const { officer, withOfficer, dialog, setOfficer } = useOfficer();
  const [sel, setSel] = useState<string | null>(null);
  const [corr, setCorr] = useState<Record<string, string>>({});
  const review = (c: LiveClaim, decision: "confirm" | "correct" | "reject") =>
    withOfficer(async (name) => {
      const value = decision === "correct" ? Number(corr[c.id]) : undefined;
      await act(apiPost(`/v1/claims/${c.id}/review`, { reviewer: name, decision, value }), decision === "reject" ? "Rejected" : "Confirmed on the map");
      claims.reload();
    });
  const draft = (topic: string) =>
    withOfficer(async () => {
      const r = await act(apiPost<{ body_en: string }>("/v1/press-releases", { topic }), "Press release drafted from confirmed figures");
      if (r) navigator.clipboard?.writeText(r.body_en).catch(() => {});
    });
  const list = claims.data ?? [];
  const topics = [...new Set(list.filter((c) => c.status === "human_confirmed").map((c) => c.topic))];
  const counts = { conflict: 0, needs_review: 0, ai_verified: 0, human_confirmed: 0 } as Record<string, number>;
  for (const c of list) counts[c.status] = (counts[c.status] ?? 0) + 1;
  return (
    <div className="flex flex-col gap-5 p-4 md:p-6">
      {dialog}
      <LiveHero kicker="Press verification · Press Verifier" title="AI checks every damage figure. An officer confirms it on the map."
        subtitle="Figures are grouped by event, metric and district across agencies and media; agreement is scored, conflicts are flagged. Only confirmed figures can go into a press release."
        right={<OfficerBadge officer={officer} onChange={() => setOfficer("")} />}>
        <div className="grid grid-cols-2 gap-2.5 md:grid-cols-4">
          <StatTile label="Conflicts" value={counts.conflict ?? 0} tone="danger" />
          <StatTile label="Needs review" value={counts.needs_review ?? 0} tone="warning" />
          <StatTile label="AI verified" value={counts.ai_verified ?? 0} tone="info" />
          <StatTile label="Human confirmed" value={counts.human_confirmed ?? 0} tone="success" />
        </div>
      </LiveHero>
      <div className="grid gap-5 xl:grid-cols-[1fr_440px]">
        <div className="flex flex-col gap-3">
          <State loading={claims.loading} error={claims.error} empty={!list.length && "No damage figures reported yet. They appear as soon as news or agencies report casualties or damage."}>
            {list.map((c) => (
              <Card key={c.id} className={cn("transition", sel === c.id && "ring-primary ring-2")} onClick={() => setSel(c.id)}>
                <CardContent className="flex flex-col gap-2 p-4">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="font-display text-lg font-bold">{METRIC_LABEL[c.metric] ?? c.metric}: {range(c.value_low, c.value_high)}</div>
                      <div className="text-muted-foreground text-xs">{c.area} · {c.topic.startsWith("drill:") ? "Drill" : c.topic} · {c.n_sources} source(s) · agreement {Math.round((c.agreement ?? 0) * 100)}%</div>
                    </div>
                    <StatusPill s={c.status} />
                  </div>
                  <div className="flex items-start gap-1.5 text-xs text-primary"><Sparkles className="mt-0.5 size-3" /> {c.analysis}</div>
                  <div className="flex flex-col gap-1.5">
                    {c.sources.map((s, k) => (
                      <div key={k} className="rounded-md border-l-2 border-primary/40 bg-muted/40 px-2.5 py-1.5 text-xs">
                        <div className="flex items-center justify-between gap-2"><b>{s.source_name}</b><span className="text-muted-foreground">{nf(s.value)} · w {s.weight}</span></div>
                        <div className="text-muted-foreground italic">“{s.quote}”</div>
                        <SourceLink url={s.url} />
                      </div>
                    ))}
                  </div>
                  {["human_confirmed", "rejected"].includes(c.status) ? (
                    <div className="text-muted-foreground text-xs">{c.status === "human_confirmed" ? `Confirmed ${nf(c.confirmed_value ?? c.value)}` : "Rejected"} by <b>{c.confirmed_by}</b></div>
                  ) : (
                    <div className="flex flex-wrap items-center gap-2">
                      <Button size="sm" disabled={c.value == null} onClick={() => review(c, "confirm")}><ShieldCheck className="size-4" /> Confirm {c.value != null && nf(c.value)}</Button>
                      <Input className="h-8 w-28" type="number" placeholder="Correct to…" value={corr[c.id] ?? ""} onChange={(e) => setCorr({ ...corr, [c.id]: e.target.value })} />
                      <Button size="sm" variant="outline" disabled={!corr[c.id]} onClick={() => review(c, "correct")}>Correct</Button>
                      <Button size="sm" variant="ghost" onClick={() => review(c, "reject")}><X className="size-4" /></Button>
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </State>
        </div>
        <div className="flex flex-col gap-4">
          <Card className="overflow-hidden"><CardContent className="p-2"><LiveMap claims={list} view="country" className="h-[380px]" onSelect={setSel} /></CardContent></Card>
          <Card>
            <CardHeader className="pb-2"><CardTitle className="flex items-center gap-2 text-sm"><FileText className="size-4 text-primary" /> Press release</CardTitle></CardHeader>
            <CardContent className="flex flex-col gap-2 text-sm">
              {topics.length ? topics.map((t) => <Button key={t} variant="outline" size="sm" onClick={() => draft(t)}>Draft from confirmed figures · {t.startsWith("drill:") ? "Drill" : t}</Button>) : <div className="text-muted-foreground text-xs">Confirm at least one figure to draft a release. Unconfirmed figures can never be included.</div>}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

/* ============================== AGENTS ============================== */
export function LiveAgents() {
  const agents = useApi<LiveAgent[]>("/v1/agents", 30_000);
  const runs = useApi<LiveRun[]>("/v1/agents/runs?limit=40", 30_000);
  const [key, setKey] = useState("");
  const run = async (id: string) => {
    await act(apiPost(`/v1/admin/agents/${id}/run`, {}, { "X-Admin-Key": key }), "Agent run finished");
    agents.reload();
    runs.reload();
  };
  return (
    <div className="flex flex-col gap-5 p-4 md:p-6">
      <LiveHero kicker="AI agents · live" title="Thirteen agents. Read and propose only."
        subtitle="Each agent calls tools through one MCP server with scoped permissions. Every run is logged with trigger, tools, model and outcome."
        right={<Input type="password" className="h-8 w-48" placeholder="Admin key to run now" value={key} onChange={(e) => setKey(e.target.value)} />} />
      <State loading={agents.loading} error={agents.error}>
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {(agents.data ?? []).map((a) => (
            <Card key={a.id} className="transition hover:shadow-md">
              <CardContent className="flex h-full flex-col gap-2 p-4">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <div className="grid size-9 place-items-center rounded-xl bg-gradient-to-br from-primary to-violet-500 text-white shadow"><Bot className="size-5" /></div>
                    <div>
                      <div className="text-sm font-semibold">{a.name}</div>
                      <div className="text-muted-foreground text-[11px] capitalize">{a.phase} · {a.every_min ? `every ${a.every_min} min` : "on demand"}</div>
                    </div>
                  </div>
                  {a.last_status && <StatusPill s={a.last_status} />}
                </div>
                <div className="text-muted-foreground text-xs">{a.description}</div>
                <div className="flex flex-wrap gap-1">{a.tools.map((t) => <span key={t} className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px]">{t}</span>)}</div>
                {a.last_summary && <div className="rounded-md bg-primary/5 p-2 text-[11px]">{a.last_summary}</div>}
                <div className="text-muted-foreground mt-auto flex items-center justify-between pt-1 text-[11px]">
                  <span>{a.runs_24h ?? 0} runs · 24h · last {ago(a.last_run)}</span>
                  {a.every_min && key && <Button size="sm" variant="ghost" onClick={() => run(a.id)}><Play className="size-3.5" /> Run</Button>}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </State>
      <Card>
        <CardHeader className="pb-2"><CardTitle className="text-sm">Run log</CardTitle></CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="text-muted-foreground text-left"><tr><th className="py-1">Agent</th><th>Trigger</th><th>Status</th><th>Items</th><th>Model</th><th>Summary</th><th>When</th></tr></thead>
            <tbody>
              {(runs.data ?? []).map((r) => (
                <tr key={r.id} className="border-t align-top">
                  <td className="py-1.5 font-medium capitalize">{r.agent_id.replace(/_/g, " ")}</td>
                  <td>{r.trigger}</td>
                  <td><StatusPill s={r.status} /></td>
                  <td className="tabular-nums">{r.items}</td>
                  <td className="font-mono">{r.model}</td>
                  <td className="text-muted-foreground max-w-[420px]">{r.summary}</td>
                  <td className="whitespace-nowrap">{ago(r.started_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}

/* ============================== COPILOT ============================== */
type Msg = { role: "user" | "ai"; text: string; refs?: { type: string; id: string; label: string }[]; model?: string };
const SUGGEST = ["Which events need attention now?", "কোন কাজগুলো অনুমোদনের অপেক্ষায়?", "What is the displacement forecast?", "Which damage figures conflict?"];
export function LiveCopilot() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const ask = async (question: string) => {
    if (!question.trim()) return;
    const lang = /[ঀ-৿]/.test(question) ? "bn" : "en";
    setMsgs((m) => [...m, { role: "user", text: question }]);
    setQ("");
    setBusy(true);
    try {
      const r = await apiPost<{ answer: string; refs: Msg["refs"]; model: string }>("/v1/copilot/ask", { question, lang });
      setMsgs((m) => [...m, { role: "ai", text: r.answer, refs: r.refs, model: r.model }]);
    } catch (e) {
      setMsgs((m) => [...m, { role: "ai", text: `Unsure: ${(e as Error).message}` }]);
    }
    setBusy(false);
  };
  return (
    <div className="flex flex-col gap-5 p-4 md:p-6">
      <LiveHero kicker="Ask Beacon · read-only copilot" title="Ask in Bangla or English" subtitle="Answers come only from live records (events, tasks, claims, forecasts, SOPs) and show what they used. It cannot send or change anything." />
      <Card>
        <CardContent className="flex min-h-[420px] flex-col gap-3 p-4">
          {!msgs.length && (
            <div className="flex flex-wrap gap-2">
              {SUGGEST.map((s) => <button key={s} onClick={() => ask(s)} className={cn("rounded-full border px-3 py-1.5 text-sm hover:border-primary/50 hover:bg-primary/5", /[ঀ-৿]/.test(s) && "bn")}>{s}</button>)}
            </div>
          )}
          {msgs.map((m, i) => (
            <div key={i} className={cn("max-w-[85%] rounded-2xl px-4 py-2.5 text-sm whitespace-pre-wrap", m.role === "user" ? "self-end bg-primary text-primary-foreground" : "bg-muted self-start", /[ঀ-৿]/.test(m.text) && "bn")}>
              {m.text}
              {m.refs && m.refs.length > 0 && <div className="mt-2 flex flex-wrap gap-1">{m.refs.slice(0, 6).map((r) => <Badge key={r.type + r.id} variant="outline" className="text-[10px]">{r.type}: {r.label}</Badge>)}</div>}
              {m.model && <div className="text-muted-foreground mt-1 font-mono text-[10px]">{m.model}</div>}
            </div>
          ))}
          {busy && <Loader2 className="text-muted-foreground size-4 animate-spin" />}
          <form className="mt-auto flex gap-2" onSubmit={(e) => { e.preventDefault(); ask(q); }}>
            <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ask Beacon…" />
            <Button type="submit" disabled={busy}><Send className="size-4" /></Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

