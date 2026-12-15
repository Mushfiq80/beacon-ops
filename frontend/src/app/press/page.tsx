import { PressView } from "@/components/views/press";
import { LivePress } from "@/components/live/live-modules";
import { ModeSwitch } from "@/components/live/kit";

export default function Page() {
  return <ModeSwitch live={<LivePress />} drill={<PressView />} />;
}
