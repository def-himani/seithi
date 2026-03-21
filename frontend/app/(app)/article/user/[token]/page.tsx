"use client";

import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import ReactMarkdown from "react-markdown";
import { apiGet } from "@/lib/api";

export default function UserArticlePublicPage() {
  const params = useParams();
  const token = String(params.token || "");

  const { data, status } = useQuery({
    queryKey: ["user-article-share", token],
    queryFn: () => apiGet<Record<string, unknown>>(`/api/user-articles/share/${token}`),
    enabled: !!token
  });

  if (status === "pending") return <div className="p-6 text-sm text-zinc-500">Loading…</div>;
  if (status === "error" || !data) return <div className="p-6 text-sm text-red-400">Not found.</div>;

  return (
    <div className="mx-auto max-w-3xl p-4">
      <h1 className="text-2xl font-bold">{String(data.title)}</h1>
      <article className="prose prose-invert mt-6 max-w-none">
        <ReactMarkdown>{String(data.content || "")}</ReactMarkdown>
      </article>
    </div>
  );
}
