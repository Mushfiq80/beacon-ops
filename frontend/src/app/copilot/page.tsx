import { CopilotView } from "@/components/views/copilot";
import { LiveCopilot } from "@/components/live/live-modules";
import { ModeSwitch } from "@/components/live/kit";

export default function Page() {
  return <ModeSwitch live={<LiveCopilot />} drill={<CopilotView />} />;
}
