"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { NewsCard } from "@/components/feed/NewsCard";
import { apiGet } from "@/lib/api";
import type { ArticleCard } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";

export default function CollectionDetailPage() {
  const params = useParams();
  const id = String(params.id || "");
  const router = useRouter();
  const supabase = createClient();

  useEffect(() => {
    void supabase.auth.getSession().then(({ data }) => {
      if (!data.session) router.replace("/login");
    });
  }, [router, supabase.auth]);

  const { data, status } = useQuery({
    queryKey: ["collection-articles", id],
    queryFn: () => apiGet<{ items: ArticleCard[] }>(`/api/collections/${id}/articles`),
    enabled: !!id
  });

  return (
    <div className="p-4">
      <Link href="/collections" className="text-sm text-amber-500 hover:underline">
        ← Collections
      </Link>
      <h1 className="mt-2 text-xl font-bold">Saved articles</h1>
      {status === "pending" ? <p className="mt-4 text-sm text-zinc-500">Loading…</p> : null}
      <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {(data?.items || []).map((a) => (
          <NewsCard key={a.id} article={a} />
        ))}
      </div>
    </div>
  );
}
