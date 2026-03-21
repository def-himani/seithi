"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { apiPost } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";

export default function CreateArticlePage() {
  const router = useRouter();
  const supabase = createClient();
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [imageUrl, setImageUrl] = useState("");
  const [published, setPublished] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  useEffect(() => {
    void supabase.auth.getSession().then(({ data }) => {
      if (!data.session) router.replace("/login");
    });
  }, [router, supabase.auth]);

  return (
    <div className="mx-auto max-w-2xl p-4">
      <Card className="border-zinc-800">
        <CardHeader>
          <CardTitle className="text-amber-500">Create article</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label>Title</Label>
            <Input value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>
          <div className="space-y-2">
            <Label>Content (markdown ok)</Label>
            <Textarea value={content} onChange={(e) => setContent(e.target.value)} rows={12} />
          </div>
          <div className="space-y-2">
            <Label>Image URL (optional)</Label>
            <Input value={imageUrl} onChange={(e) => setImageUrl(e.target.value)} placeholder="https://…" />
          </div>
          <label className="flex items-center gap-2 text-sm text-zinc-300">
            <input type="checkbox" checked={published} onChange={(e) => setPublished(e.target.checked)} />
            Publish
          </label>
          {msg ? <p className="text-sm text-zinc-400">{msg}</p> : null}
          <Button
            onClick={async () => {
              setMsg(null);
              try {
                const res = await apiPost<{ share_token: string }>("/api/user-articles", {
                  title,
                  content,
                  image_url: imageUrl || null,
                  published
                });
                setMsg(`Saved. Share token: ${res.share_token}`);
                router.push("/profile");
              } catch {
                setMsg("Failed — are you signed in?");
              }
            }}
          >
            Publish / Save
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
