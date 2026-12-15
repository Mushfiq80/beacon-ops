import { RespondView } from "@/components/views/respond";
import { LiveRespond } from "@/components/live/live-modules";
import { ModeSwitch } from "@/components/live/kit";

export default function Page() {
  return <ModeSwitch live={<LiveRespond />} drill={<RespondView />} />;
}
