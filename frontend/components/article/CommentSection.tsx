"use client";

import { useEffect, useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiGet, apiPost } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";

type C = { id: string; content: string; created_at: string | null; user_id: string };

export function CommentSection({ articleId }: { articleId: string }) {
  const [items, setItems] = useState<C[]>([]);
  const [text, setText] = useState("");
  const supabase = useMemo(() => createClient(), []);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      const res = await apiGet<{ items: C[] }>(`/api/articles/${articleId}/comments`);
      if (!cancelled) setItems(res.items);
    })();
    return () => {
      cancelled = true;
    };
  }, [articleId]);

  useEffect(() => {
    const channel = supabase
      .channel(`comments-${articleId}`)
      .on(
        "postgres_changes",
        { event: "INSERT", schema: "public", table: "comments", filter: `article_id=eq.${articleId}` },
        (payload) => {
          const row = payload.new as Record<string, unknown>;
          setItems((prev) => [
            {
              id: String(row.id),
              content: String(row.content),
              created_at: row.created_at ? String(row.created_at) : null,
              user_id: String(row.user_id)
            },
            ...prev
          ]);
        }
      )
      .subscribe();
    return () => {
      void supabase.removeChannel(channel);
    };
  }, [articleId, supabase]);

  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-zinc-200">Comments</h3>
      <form
        className="flex gap-2"
        onSubmit={async (e) => {
          e.preventDefault();
          if (!text.trim()) return;
          try {
            await apiPost(`/api/articles/${articleId}/comments`, { content: text.trim() });
            setText("");
            const res = await apiGet<{ items: C[] }>(`/api/articles/${articleId}/comments`);
            setItems(res.items);
          } catch {
            /* auth required */
          }
        }}
      >
        <Input value={text} onChange={(e) => setText(e.target.value)} placeholder="Add a comment…" />
        <Button type="submit" variant="secondary">
          Post
        </Button>
      </form>
      <ul className="space-y-2 text-sm">
        {items.map((c) => (
          <li key={c.id} className="rounded-md border border-zinc-800 bg-zinc-900/60 p-3">
            <div className="text-xs text-zinc-500">{c.user_id.slice(0, 8)}… · {c.created_at || ""}</div>
            <div className="mt-1 text-zinc-200">{c.content}</div>
          </li>
        ))}
      </ul>
    </div>
  );
}
