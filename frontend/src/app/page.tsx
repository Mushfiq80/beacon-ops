import { OverviewView } from "@/components/views/overview";
import { NationalConsole } from "@/components/national/console";
import { ModeSwitch } from "@/components/live/kit";

export default function Page() {
  return <ModeSwitch live={<NationalConsole />} drill={<OverviewView />} />;
}
