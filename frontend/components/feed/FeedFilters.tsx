"use client";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useFilterStore, type DatePreset } from "@/store/filterStore";
import { cn } from "@/lib/utils";

const genres = [
  "technology",
  "sports",
  "finance",
  "politics",
  "health",
  "science",
  "entertainment",
  "world"
];

export function FeedFilters() {
  const {
    category,
    setCategory,
    genre,
    setGenre,
    datePreset,
    setDatePreset,
    customFrom,
    customTo,
    setCustomRange
  } = useFilterStore();

  return (
    <div className="space-y-3 border-b border-zinc-800 p-4">
      <div className="flex flex-wrap gap-2">
        <span className="w-full text-xs font-semibold text-zinc-500">Category</span>
        {(["latest", "trending"] as const).map((c) => (
          <Button key={c} size="sm" variant={category === c ? "default" : "secondary"} onClick={() => setCategory(c)}>
            {c === "latest" ? "Latest" : "Trending"}
          </Button>
        ))}
      </div>
      <div className="flex flex-wrap gap-2">
        <span className="w-full text-xs font-semibold text-zinc-500">Genre</span>
        <Button size="sm" variant={genre === null ? "default" : "outline"} onClick={() => setGenre(null)}>
          All
        </Button>
        {genres.map((g) => (
          <Button
            key={g}
            size="sm"
            variant={genre === g ? "default" : "outline"}
            className={cn("capitalize")}
            onClick={() => setGenre(g)}
          >
            {g}
          </Button>
        ))}
      </div>
      <div className="flex flex-wrap gap-2">
        <span className="w-full text-xs font-semibold text-zinc-500">Date</span>
        {(
          [
            ["all", "All"],
            ["today", "Today"],
            ["7d", "7 days"],
            ["30d", "30 days"],
            ["custom", "Custom"]
          ] as [DatePreset, string][]
        ).map(([k, lab]) => (
          <Button key={k} size="sm" variant={datePreset === k ? "default" : "secondary"} onClick={() => setDatePreset(k)}>
            {lab}
          </Button>
        ))}
      </div>
      {datePreset === "custom" ? (
        <div className="flex flex-wrap gap-2">
          <Input type="date" value={customFrom} onChange={(e) => setCustomRange(e.target.value, customTo)} />
          <Input type="date" value={customTo} onChange={(e) => setCustomRange(customFrom, e.target.value)} />
        </div>
      ) : null}
    </div>
  );
}
