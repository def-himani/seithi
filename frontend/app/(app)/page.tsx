"use client";

import { useInfiniteQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useRef } from "react";
import { FeedFilters } from "@/components/feed/FeedFilters";
import { NewsCard } from "@/components/feed/NewsCard";
import { SaveToCollectionModal } from "@/components/collections/SaveToCollectionModal";
import type { ArticleCard } from "@/lib/api";
import { API_BASE, getFeed } from "@/lib/api";
import { feedQueryDates } from "@/lib/feedParams";
import { useFilterStore } from "@/store/filterStore";
import { useState } from "react";

export default function HomePage() {
  const { category, genre, datePreset, customFrom, customTo } = useFilterStore();
  const [saveArticle, setSaveArticle] = useState<ArticleCard | null>(null);
  const [saveOpen, setSaveOpen] = useState(false);
  const dates = useMemo(
    () => feedQueryDates(datePreset, customFrom, customTo),
    [datePreset, customFrom, customTo]
  );

  const { data, fetchNextPage, hasNextPage, isFetchingNextPage, status, error, refetch, isRefetching } = useInfiniteQuery({
    queryKey: ["feed", category, genre, datePreset, customFrom, customTo],
    initialPageParam: 0,
    queryFn: async ({ pageParam }) =>
      getFeed({
        category,
        ...(genre ? { genre } : {}),
        limit: "20",
        offset: String(pageParam),
        ...dates
      }),
    getNextPageParam: (lastPage, allPages) => {
      const loaded = allPages.reduce((n, p) => n + p.items.length, 0);
      if (loaded >= (lastPage.total || 0)) return undefined;
      return loaded;
    }
  });

  const items = data?.pages.flatMap((p) => p.items) ?? [];
  const feedTotal = data?.pages[0]?.total ?? 0;
  const sentinelRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = sentinelRef.current;
    if (!el) return;
    const obs = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting && hasNextPage && !isFetchingNextPage) void fetchNextPage();
      },
      { rootMargin: "200px" }
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, [fetchNextPage, hasNextPage, isFetchingNextPage]);

  return (
    <div>
      <FeedFilters />
      <div className="p-4">
        {status === "pending" ? <p className="text-sm text-zinc-500">Loading feed…</p> : null}
        {status === "error" ? (
          <div className="mb-4 rounded-lg border border-red-500/40 bg-red-500/10 p-4 text-sm">
            <p className="font-medium text-red-300">Could not load feed</p>
            <p className="mt-2 text-zinc-400">
              Request URL: <code className="break-all rounded bg-zinc-900 px-1 text-xs">{API_BASE}/api/feed</code>
            </p>
            <p className="mt-1 text-xs text-zinc-500">
              {(error as Error)?.message ||
                "Network or CORS error — check that the backend is running and CORS_ORIGINS includes this page's origin."}
            </p>
            <button
              type="button"
              className="mt-3 rounded-md bg-zinc-800 px-3 py-1.5 text-xs font-medium text-zinc-100 hover:bg-zinc-700"
              onClick={() => void refetch()}
            >
              {isRefetching ? "Retrying…" : "Retry"}
            </button>
          </div>
        ) : null}
        {status === "success" && items.length === 0 ? (
          <div className="mb-4 rounded-lg border border-amber-600/40 bg-amber-500/10 p-4 text-sm text-zinc-200">
            <p className="font-medium text-amber-400">No articles to show</p>
            <p className="mt-2 text-zinc-400">
              The API returned <strong>{feedTotal}</strong> article(s) for this filter (loaded from{" "}
              <code className="break-all rounded bg-zinc-900 px-1 text-xs">{API_BASE}</code>). If the count is 0, the{" "}
              <code className="rounded bg-zinc-800 px-1">articles</code> table is empty or filters exclude everything.
            </p>
            <ul className="mt-2 list-inside list-disc text-zinc-400">
              <li>
                Set <strong>Date → All</strong> — &quot;Today&quot; can hide items if story timestamps are not in your local day.
              </li>
              <li>
                Run ingestion:{" "}
                <code className="rounded bg-zinc-900 px-1 text-xs">cd backend && python scripts/ingest.py</code>
              </li>
              <li>
                Ensure <code className="rounded bg-zinc-900 px-1 text-xs">NEXT_PUBLIC_API_URL</code> points at your FastAPI
                server (e.g. <code className="text-xs">http://localhost:8000</code>).
              </li>
            </ul>
            <p className="mt-1 text-xs text-zinc-500">
              Rows only insert after classify + embed succeed; use embedding model <code>gemini-embedding-001</code> (768-d) with
              the current backend.
            </p>
          </div>
        ) : null}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {items.map((a) => (
            <NewsCard
              key={a.id}
              article={a}
              onSave={(x) => {
                setSaveArticle(x);
                setSaveOpen(true);
              }}
            />
          ))}
        </div>
        <div ref={sentinelRef} className="h-8" />
        {isFetchingNextPage ? <p className="py-4 text-center text-xs text-zinc-500">Loading more…</p> : null}
      </div>
      <SaveToCollectionModal open={saveOpen} onOpenChange={setSaveOpen} article={saveArticle} />
    </div>
  );
}
