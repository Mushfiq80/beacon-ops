import { LiveWatch } from "@/components/live/live-watch";
import { ModeSwitch } from "@/components/live/kit";
import { NoBackend } from "@/components/national/no-backend";

export default function Page() {
  return <ModeSwitch live={<LiveWatch />} drill={<NoBackend what="Global event watch" />} />;
}
