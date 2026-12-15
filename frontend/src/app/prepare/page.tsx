import { PrepareView } from "@/components/views/prepare";
import { LivePrepare } from "@/components/live/live-modules";
import { ModeSwitch } from "@/components/live/kit";

export default function Page() {
  return <ModeSwitch live={<LivePrepare />} drill={<PrepareView />} />;
}
