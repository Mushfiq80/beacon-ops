import { Suspense } from "react";
import { RiskMatrix } from "@/components/national/matrix";
import { ModeSwitch } from "@/components/live/kit";
import { NoBackend } from "@/components/national/no-backend";

export default function Page() {
  return (
    <ModeSwitch
      live={<Suspense><RiskMatrix /></Suspense>}
      drill={<NoBackend what="The 64-district risk matrix" />}
    />
  );
}
