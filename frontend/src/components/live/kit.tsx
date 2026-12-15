"use client";

/* Shared building blocks for the live views: mode switch, officer gate, hero, stat tiles,
   hazard chips, empty/error states. */

import { useEffect, useRef, useState, type ReactNode } from "react";
import { AlertTriangle, CloudOff, Loader2, Radio, ShieldCheck, Sparkles, UserCheck } from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { API_URL, HZ_BN, HZ_VAR, useMode } from "@/lib/live";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";

/** Renders the live or the drill version of a module. */
export function ModeSwitch({ live, drill }: { live: ReactNode; drill: ReactNode }) {
  const mode = useMode((s) => s.mode);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const t = setTimeout(() => setReady(true), 0);
    return () => clearTimeout(t);
  }, []);
  if (!ready) return <div className="p-6"><Loader2 className="text-muted-foreground size-5 animate-spin" /></div>;
  return <>{mode === "live" && API_URL ? live : drill}</>;
}

export function ModeToggle() {
  const { mode, setMode } = useMode();
  if (!API_URL) return null;
  return (
    <div className="bg-muted/70 flex items-center rounded-full p-0.5 text-xs font-semibold">
      {(["live", "drill"] as const).map((m) => (
        <button
          key={m}
          onClick={() => setMode(m)}
          className={cn(
            "flex items-center gap-1.5 rounded-full px-3 py-1 transition-all",
            mode === m ? (m === "live" ? "bg-emerald-600 text-white shadow-sm" : "bg-amber-500 text-black shadow-sm") : "text-muted-foreground hover:text-foreground"
          )}
        >
          {m === "live" ? <Radio className="size-3.5" /> : <Sparkles className="size-3.5" />}
          {m === "live" ? "Live" : "Drill"}
        </button>
      ))}
    </div>
  );
}

/** Ask once for the officer's name; every decision is recorded against it. */
export function useOfficer() {
  const { officer, setOfficer } = useMode();
  const [open, setOpen] = useState(false);
  const pending = useRef<((n: string) => void) | null>(null);
  const withOfficer = (fn: (name: string) => void) => {
    if (officer.trim().length >= 2) fn(officer.trim());
    else {
      pending.current = fn;
      setOpen(true);
    }
  };
  const dialog = (
    <OfficerDialog
      open={open}
      onOpenChange={setOpen}
      onSave={(n) => {
        setOfficer(n);
        setOpen(false);
        pending.current?.(n);
        pending.current = null;
      }}
    />
  );
  return { officer, withOfficer, dialog, setOfficer };
}

function OfficerDialog({ open, onOpenChange, onSave }: { open: boolean; onOpenChange: (o: boolean) => void; onSave: (n: string) => void }) {
  const [name, setName] = useState("");
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2"><UserCheck className="size-5 text-primary" /> Who is approving?</DialogTitle>
          <DialogDescription>Every approval, confirmation and rejection is recorded against a named officer in the audit log.</DialogDescription>
        </DialogHeader>
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (name.trim().length >= 2) onSave(name.trim());
          }}
        >
          <Input autoFocus placeholder="e.g. Duty Officer Rahman" value={name} onChange={(e) => setName(e.target.value)} />
          <Button type="submit" disabled={name.trim().length < 2}>Continue</Button>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export async function act<T>(p: Promise<T>, ok: string) {
  try {
    const r = await p;
    toast.success(ok);
    return r;
  } catch (e) {
    toast.error((e as Error).message);
    return null;
  }
}

export function LiveHero({ kicker, title, subtitle, children, right }: { kicker: string; title: string; subtitle?: string; children?: ReactNode; right?: ReactNode }) {
  return (
    <div className="hero-glow relative overflow-hidden rounded-2xl border p-5 md:p-7">
      <div className="relative flex flex-wrap items-start gap-4">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 font-mono text-[11px] font-semibold tracking-[.16em] text-primary uppercase">
            <span className="relative flex size-2">
              <span className="absolute inline-flex size-full animate-ping rounded-full bg-emerald-500 opacity-70" />
              <span className="relative inline-flex size-2 rounded-full bg-emerald-500" />
            </span>
            {kicker}
          </div>
          <h1 className="font-display mt-2 text-2xl leading-tight font-extrabold tracking-tight md:text-3xl">{title}</h1>
          {subtitle && <p className="text-muted-foreground mt-1.5 max-w-3xl text-sm md:text-[15px]">{subtitle}</p>}
        </div>
        {right}
      </div>
      {children && <div className="relative mt-5">{children}</div>}
    </div>
  );
}

export function StatTile({ label, value, sub, tone = "default", icon }: { label: string; value: ReactNode; sub?: ReactNode; tone?: "default" | "danger" | "warning" | "success" | "info"; icon?: ReactNode }) {
  const tones = {
    default: "from-primary/10",
    danger: "from-red-500/15",
    warning: "from-amber-500/15",
    success: "from-emerald-500/15",
    info: "from-sky-500/15",
  };
  return (
    <div className={cn("glass-tile relative overflow-hidden rounded-xl border bg-gradient-to-br to-transparent p-3.5", tones[tone])}>
      <div className="text-muted-foreground flex items-center justify-between text-[11px] font-semibold tracking-wide uppercase">
        {label}
        {icon}
      </div>
      <div className="font-display mt-1 text-2xl font-extrabold tabular-nums">{value}</div>
      {sub && <div className="text-muted-foreground mt-0.5 truncate text-xs">{sub}</div>}
    </div>
  );
}

export function HazardChip({ hazard, bn = false, className }: { hazard: string; bn?: boolean; className?: string }) {
  const v = HZ_VAR[hazard] ?? "--hz-road";
  return (
    <span
      className={cn("inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold capitalize", className)}
      style={{ color: `var(${v})`, background: `color-mix(in srgb, var(${v}) 14%, transparent)` }}
    >
      <span className="size-1.5 rounded-full" style={{ background: `var(${v})` }} />
      {bn ? HZ_BN[hazard] ?? hazard : hazard}
    </span>
  );
}

export function SeverityDots({ n }: { n: number }) {
  return (
    <span className="inline-flex items-center gap-0.5" title={`Severity ${n}/5`}>
      {[1, 2, 3, 4, 5].map((i) => (
        <span key={i} className={cn("h-2.5 w-1.5 rounded-sm", i <= n ? (n >= 4 ? "bg-red-500" : n >= 3 ? "bg-amber-500" : "bg-emerald-500") : "bg-muted")} />
      ))}
    </span>
  );
}

export function State({ loading, error, empty, children }: { loading?: boolean; error?: string | null; empty?: boolean | string; children?: ReactNode }) {
  if (loading)
    return (
      <div className="text-muted-foreground flex items-center gap-2 p-6 text-sm">
        <Loader2 className="size-4 animate-spin" /> Loading live data…
      </div>
    );
  if (error)
    return (
      <div className="flex items-start gap-3 rounded-xl border border-red-500/30 bg-red-500/5 p-4 text-sm">
        <CloudOff className="mt-0.5 size-5 text-red-500" />
        <div>
          <div className="font-semibold">Backend not reachable</div>
          <div className="text-muted-foreground break-all">{error}</div>
          <div className="text-muted-foreground mt-1">Switch to Drill mode to use the training scenario.</div>
        </div>
      </div>
    );
  if (empty)
    return (
      <div className="text-muted-foreground flex items-center gap-2 rounded-xl border border-dashed p-6 text-sm">
        <ShieldCheck className="size-4" /> {typeof empty === "string" ? empty : "Nothing here right now."}
      </div>
    );
  return <>{children}</>;
}

export function StatusPill({ s }: { s: string }) {
  const map: Record<string, ["success" | "warning" | "danger" | "info" | "official" | "outline", string]> = {
    ai_verified: ["info", "AI verified"],
    conflict: ["danger", "Conflict"],
    needs_review: ["warning", "Needs review"],
    unsure: ["outline", "Unsure"],
    human_confirmed: ["success", "Confirmed"],
    rejected: ["outline", "Rejected"],
    pending_approval: ["warning", "Awaiting approval"],
    sent: ["success", "Approved · queued"],
    pending: ["warning", "Pending"],
    verified: ["success", "Verified"],
    proposed: ["warning", "Proposed"],
    approved: ["success", "Approved"],
    ok: ["success", "OK"],
    error: ["danger", "Error"],
    needs_approval: ["warning", "Needs approval"],
    running: ["info", "Running"],
    watch: ["info", "Watch"],
    warning: ["danger", "Warning"],
    active: ["warning", "Active"],
    recovery: ["outline", "Recovery"],
  };
  const [v, l] = map[s] ?? ["outline", s.replace(/_/g, " ")];
  return <Badge variant={v}>{l}</Badge>;
}

export function Warn({ children }: { children: ReactNode }) {
  return (
    <div className="flex items-start gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs">
      <AlertTriangle className="mt-0.5 size-3.5 shrink-0 text-amber-600" />
      <div>{children}</div>
    </div>
  );
}
