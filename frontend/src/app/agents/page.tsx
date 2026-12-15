import { AgentsView } from "@/components/views/agents";
import { LiveAgents } from "@/components/live/live-modules";
import { ModeSwitch } from "@/components/live/kit";

export default function Page() {
  return <ModeSwitch live={<LiveAgents />} drill={<AgentsView />} />;
}
