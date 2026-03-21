"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";

type Col = { id: string; name: string; article_count: number; is_default?: boolean };

export default function CollectionsPage() {
  const router = useRouter();
  const supabase = createClient();

  useEffect(() => {
    void supabase.auth.getSession().then(({ data }) => {
      if (!data.session) router.replace("/login");
    });
  }, [router, supabase.auth]);

  const { data, status } = useQuery({
    queryKey: ["collections"],
    queryFn: () => apiGet<{ items: Col[] }>("/api/collections")
  });

  return (
    <div className="p-4">
      <h1 className="mb-4 text-xl font-bold text-zinc-100">Collections</h1>
      {status === "pending" ? <p className="text-sm text-zinc-500">Loading…</p> : null}
      {status === "error" ? <p className="text-sm text-red-400">Sign in required.</p> : null}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {(data?.items || []).map((c) => (
          <Link key={c.id} href={`/collections/${c.id}`}>
            <Card className="h-full transition-colors hover:border-amber-600/40">
              <CardHeader>
                <CardTitle className="text-base">{c.name}</CardTitle>
              </CardHeader>
              <CardContent className="text-sm text-zinc-500">{c.article_count} articles</CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
