"use client";

import { formatDistanceToNow } from "date-fns";
import Link from "next/link";
import { Star } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import type { ArticleCard } from "@/lib/api";
import { cn } from "@/lib/utils";

export function NewsCard({ article, onSave }: { article: ArticleCard; onSave?: (a: ArticleCard) => void }) {
  const t = article.published_at ? formatDistanceToNow(new Date(article.published_at), { addSuffix: true }) : "";

  return (
    <Card className="overflow-hidden transition-colors hover:border-amber-600/40">
      <Link href={`/article/${article.id}`}>
        <div className="aspect-video w-full bg-zinc-800">
          {article.image_url ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={article.image_url} alt="" className="h-full w-full object-cover" />
          ) : (
            <div className="flex h-full items-center justify-center text-xs text-zinc-500">No image</div>
          )}
        </div>
      </Link>
      <CardContent className="space-y-2 p-3">
        <div className="flex items-start justify-between gap-2">
          <Link href={`/article/${article.id}`} className="line-clamp-2 text-sm font-semibold leading-snug hover:text-amber-400">
            {article.title}
          </Link>
          <button
            type="button"
            className={cn("shrink-0 text-zinc-500 hover:text-amber-400")}
            aria-label="Save"
            onClick={(e) => {
              e.preventDefault();
              onSave?.(article);
            }}
          >
            <Star className="h-4 w-4" />
          </button>
        </div>
        <p className="line-clamp-2 text-xs text-zinc-400">{article.summary}</p>
        <div className="flex flex-wrap items-center gap-2 text-[11px] text-zinc-500">
          <span>{article.source_name || "Source"}</span>
          <span>·</span>
          <span>{t}</span>
          {article.genre_slug ? <Badge variant="outline">{article.genre_slug}</Badge> : null}
        </div>
      </CardContent>
    </Card>
  );
}
