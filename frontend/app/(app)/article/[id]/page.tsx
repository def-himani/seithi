"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Mic, Share2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import { CommentSection } from "@/components/article/CommentSection";
import { SaveToCollectionModal } from "@/components/collections/SaveToCollectionModal";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useVoice } from "@/hooks/useVoice";
import type { ArticleCard } from "@/lib/api";
import { apiGet, apiPost } from "@/lib/api";
import { cn } from "@/lib/utils";

export default function ArticlePage() {
  const params = useParams();
  const id = String(params.id || "");
  const [q, setQ] = useState("");
  const [answer, setAnswer] = useState("");
  const [saveOpen, setSaveOpen] = useState(false);
  const [bullets, setBullets] = useState<string[]>([]);
  const [summaryLoading, setSummaryLoading] = useState(false);

  const { data, status } = useQuery({
    queryKey: ["article", id],
    queryFn: () => apiGet<Record<string, unknown>>(`/api/articles/${id}`),
    enabled: !!id
  });

  const relatedQ = useQuery({
    queryKey: ["related", id],
    queryFn: () => apiGet<{ items: ArticleCard[] }>(`/api/articles/${id}/related`),
    enabled: !!id
  });

  const ask = useCallback(
    async (question: string) => {
      const qq = question.trim();
      if (!qq || !id) return;
      try {
        const res = await apiPost<{ answer: string }>(`/api/articles/${id}/answer`, { question: qq });
        setAnswer(res.answer);
      } catch {
        setAnswer("Could not get an answer.");
      }
    },
    [id]
  );

  const { listening, start, supported } = useVoice((t) => {
    setQ(t);
    void ask(t);
  });

  useEffect(() => {
    if (!id) return;
    setSummaryLoading(true);
    apiPost<{ bullets: string[] }>(`/api/articles/${id}/summarise`)
      .then((r) => setBullets(r.bullets || []))
      .catch(() => setBullets([]))
      .finally(() => setSummaryLoading(false));
  }, [id]);

  if (status === "pending") return <div className="p-6 text-sm text-zinc-500">Loading…</div>;
  if (status === "error" || !data) return <div className="p-6 text-sm text-red-400">Article not found.</div>;

  const hashtags = (data.hashtags as string[]) || [];
  const card: ArticleCard = {
    id: String(data.id),
    title: String(data.title),
    summary: data.summary as string | null,
    url: String(data.url),
    image_url: data.image_url as string | null,
    source_name: data.source_name as string | null,
    genre_slug: data.genre_slug as string | null,
    published_at: data.published_at as string | null
  };

  return (
    <div className="mx-auto grid max-w-6xl gap-6 p-4 lg:grid-cols-[1fr_280px]">
      <div className="space-y-4">
        <div>
          <h1 className="text-2xl font-bold text-zinc-50">{String(data.title)}</h1>
          <p className="mt-2 text-sm text-zinc-500">
            {String(data.source_name || "")} · {String(data.published_at || "")}
          </p>
        </div>
        <Card className="border-amber-600/40 bg-amber-500/5">
          <CardHeader>
            <CardTitle className="text-base text-amber-400">AI summary</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-zinc-200">
            {summaryLoading ? <p>Generating…</p> : null}
            <ul className="list-disc space-y-1 pl-5">
              {bullets.map((b, i) => (
                <li key={i}>{b}</li>
              ))}
            </ul>
            <Button
              size="sm"
              variant="secondary"
              className="mt-3"
              disabled={summaryLoading}
              onClick={() => {
                setSummaryLoading(true);
                apiPost<{ bullets: string[] }>(`/api/articles/${id}/summarise`)
                  .then((r) => setBullets(r.bullets || []))
                  .finally(() => setSummaryLoading(false));
              }}
            >
              Refresh summary
            </Button>
          </CardContent>
        </Card>
        <div className="flex flex-wrap gap-2">
          <Input
            className="max-w-md"
            placeholder="Ask something about this article…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          {supported ? (
            <Button
              type="button"
              variant="outline"
              size="icon"
              className={cn(listening && "animate-pulseRing border-red-500 text-red-400")}
              onClick={() => start()}
            >
              <Mic className="h-4 w-4" />
            </Button>
          ) : null}
          <Button variant="secondary" onClick={() => void ask(q)} disabled={!q.trim()}>
            Ask
          </Button>
        </div>
        {answer ? <p className="rounded-md border border-zinc-800 bg-zinc-900 p-3 text-sm text-zinc-200">{answer}</p> : null}
        <div className="flex flex-wrap gap-2">
          {hashtags.map((h) => (
            <Badge key={h} variant="outline">
              {h}
            </Badge>
          ))}
        </div>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            onClick={() => {
              void navigator.clipboard.writeText(typeof window !== "undefined" ? window.location.href : "");
            }}
          >
            <Share2 className="mr-2 h-4 w-4" />
            Share
          </Button>
          <Button variant="outline" onClick={() => setSaveOpen(true)}>
            Save
          </Button>
        </div>
        <article className="prose prose-invert max-w-none prose-p:text-zinc-300 prose-headings:text-zinc-100">
          <ReactMarkdown>{String(data.content || data.summary || "")}</ReactMarkdown>
        </article>
        <CommentSection articleId={id} />
      </div>
      <aside className="space-y-4">
        <h3 className="text-sm font-semibold text-zinc-300">Related</h3>
        <div className="space-y-3">
          {(relatedQ.data?.items || []).map((r) => (
            <Link
              key={r.id}
              href={`/article/${r.id}`}
              className="block rounded-md border border-zinc-800 bg-zinc-900 p-2 hover:border-amber-600/40"
            >
              <div className="text-xs font-medium text-zinc-200">{r.title}</div>
            </Link>
          ))}
        </div>
      </aside>
      <SaveToCollectionModal open={saveOpen} onOpenChange={setSaveOpen} article={card} />
    </div>
  );
}
