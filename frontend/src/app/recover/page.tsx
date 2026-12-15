import { RecoverView } from "@/components/views/recover";
import { LiveRecover } from "@/components/live/live-modules";
import { ModeSwitch } from "@/components/live/kit";

export default function Page() {
  return <ModeSwitch live={<LiveRecover />} drill={<RecoverView />} />;
}
