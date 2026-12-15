import { IntelView } from "@/components/views/intel";
import { LiveIntel } from "@/components/live/live-modules";
import { ModeSwitch } from "@/components/live/kit";

export default function Page() {
  return <ModeSwitch live={<LiveIntel />} drill={<IntelView />} />;
}
