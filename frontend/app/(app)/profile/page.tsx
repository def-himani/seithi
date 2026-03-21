"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";

export default function ProfilePage() {
  const router = useRouter();
  const supabase = createClient();

  useEffect(() => {
    void supabase.auth.getSession().then(({ data }) => {
      if (!data.session) router.replace("/login");
    });
  }, [router, supabase.auth]);

  const profileQ = useQuery({
    queryKey: ["profile"],
    queryFn: () => apiGet<{ created_articles: number; total_views: number; collections: number }>("/api/profile")
  });

  const articlesQ = useQuery({
    queryKey: ["my-articles"],
    queryFn: () => apiGet<{ items: { id: string; title: string; view_count: number; published: boolean; share_token: string }[] }>(
      "/api/user-articles"
    )
  });

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold">Profile</h1>
        <Button
          variant="secondary"
          onClick={async () => {
            await supabase.auth.signOut();
            router.replace("/login");
          }}
        >
          Sign out
        </Button>
      </div>
      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm text-zinc-500">Articles</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-bold">{profileQ.data?.created_articles ?? "—"}</CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-sm text-zinc-500">Views</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-bold">{profileQ.data?.total_views ?? "—"}</CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-sm text-zinc-500">Collections</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-bold">{profileQ.data?.collections ?? "—"}</CardContent>
        </Card>
      </div>
      <div>
        <h2 className="mb-2 text-sm font-semibold text-zinc-400">Your articles</h2>
        <div className="space-y-2">
          {(articlesQ.data?.items || []).map((a) => (
            <div key={a.id} className="flex items-center justify-between rounded-md border border-zinc-800 bg-zinc-900 p-3 text-sm">
              <div>
                <div className="font-medium">{a.title}</div>
                <div className="text-xs text-zinc-500">
                  {a.published ? "Published" : "Draft"} · {a.view_count} views
                </div>
              </div>
              <Button size="sm" variant="outline" asChild>
                <Link href={`/article/user/${a.share_token}`}>Open share</Link>
              </Button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
