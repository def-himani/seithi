"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { ArticleCard } from "@/lib/api";
import { apiGet, apiPost } from "@/lib/api";

type Col = { id: string; name: string; is_default?: boolean };

export function SaveToCollectionModal({
  open,
  onOpenChange,
  article
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  article: ArticleCard | null;
}) {
  const qc = useQueryClient();
  const [selected, setSelected] = useState<Record<string, boolean>>({});
  const [newName, setNewName] = useState("");

  const { data } = useQuery({
    queryKey: ["collections"],
    queryFn: () => apiGet<{ items: Col[] }>("/api/collections"),
    enabled: open
  });

  const createMut = useMutation({
    mutationFn: (name: string) => apiPost<Col>("/api/collections", { name }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["collections"] })
  });

  const saveMut = useMutation({
    mutationFn: async () => {
      if (!article) return;
      const ids = Object.entries(selected)
        .filter(([, v]) => v)
        .map(([k]) => k);
      for (const cid of ids) {
        await apiPost(`/api/collections/${cid}/articles`, { article_id: article.id });
      }
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["collections"] });
      onOpenChange(false);
    }
  });

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Save to collection</DialogTitle>
        </DialogHeader>
        <div className="max-h-64 space-y-3 overflow-y-auto py-2">
          {(data?.items || []).map((c) => (
            <label key={c.id} className="flex cursor-pointer items-center gap-2 text-sm">
              <Checkbox
                checked={!!selected[c.id]}
                onCheckedChange={(v) => setSelected((s) => ({ ...s, [c.id]: v === true }))}
              />
              <span>{c.name}</span>
            </label>
          ))}
        </div>
        <div className="space-y-2 border-t border-zinc-800 pt-3">
          <Label>New collection</Label>
          <div className="flex gap-2">
            <Input value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="Name" />
            <Button
              type="button"
              variant="secondary"
              disabled={!newName.trim()}
              onClick={() => createMut.mutate(newName.trim())}
            >
              Create
            </Button>
          </div>
        </div>
        <Button className="w-full" disabled={!article || saveMut.isPending} onClick={() => saveMut.mutate()}>
          Done
        </Button>
      </DialogContent>
    </Dialog>
  );
}
