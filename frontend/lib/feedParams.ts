import { startOfDay, subDays } from "date-fns";
import type { DatePreset } from "@/store/filterStore";

export function feedQueryDates(preset: DatePreset, customFrom: string, customTo: string): Record<string, string> {
  const now = new Date();
  if (preset === "all") return {};
  if (preset === "today") return { from: startOfDay(now).toISOString() };
  if (preset === "7d") return { from: subDays(now, 7).toISOString() };
  if (preset === "30d") return { from: subDays(now, 30).toISOString() };
  if (preset === "custom" && customFrom) {
    const o: Record<string, string> = { from: new Date(customFrom).toISOString() };
    if (customTo) o.to = new Date(customTo).toISOString();
    return o;
  }
  return {};
}
