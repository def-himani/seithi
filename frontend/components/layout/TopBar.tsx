"use client";

import Link from "next/link";
import { Mic, Moon, PanelRightClose, PanelRightOpen, Search, Sun, User } from "lucide-react";
import { useCallback, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useVoice } from "@/hooks/useVoice";
import { apiSearchStream } from "@/lib/api";
import { useFilterStore } from "@/store/filterStore";
import { usePanelStore } from "@/store/panelStore";
import { cn } from "@/lib/utils";

export function TopBar() {
  const { searchQuery, setSearchQuery } = useFilterStore();
  const [local, setLocal] = useState(searchQuery);
  const { theme, toggleTheme, chatOpen, toggleChat } = usePanelStore();
  const [stream, setStream] = useState("");
  const [streaming, setStreaming] = useState(false);

  const onVoice = useCallback(
    (t: string) => {
      setLocal(t);
      setSearchQuery(t);
      void runSearch(t);
    },
    [setSearchQuery]
  );

  const { listening, start, supported } = useVoice(onVoice);

  async function runSearch(q: string) {
    const query = q.trim();
    if (!query) return;
    setStreaming(true);
    setStream("");
    try {
      await apiSearchStream(query, (chunk) => setStream((s) => s + chunk));
    } catch {
      setStream("Search failed. Is the API running?");
    } finally {
      setStreaming(false);
    }
  }

  return (
    <header className="sticky top-0 z-40 border-b border-zinc-800 bg-zinc-950/90 backdrop-blur">
      <div className="flex h-14 items-center gap-3 px-3 md:px-4">
        <Link href="/" className="shrink-0 text-lg font-bold text-amber-500">
          Seithi
        </Link>
        <form
          className="flex flex-1 items-center gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            setSearchQuery(local);
            void runSearch(local);
          }}
        >
          <div className="relative flex flex-1">
            <Search className="pointer-events-none absolute left-2 top-2.5 h-4 w-4 text-zinc-500" />
            <Input
              className="pl-8 pr-10"
              placeholder="Semantic search…"
              value={local}
              onChange={(e) => setLocal(e.target.value)}
            />
            {supported ? (
              <button
                type="button"
                onClick={() => start()}
                className={cn(
                  "absolute right-1 top-1 flex h-7 w-7 items-center justify-center rounded-md text-zinc-400 hover:bg-zinc-800",
                  listening && "animate-pulseRing text-red-400"
                )}
                aria-label="Voice search"
              >
                <Mic className="h-4 w-4" />
              </button>
            ) : null}
          </div>
          <Button type="submit" variant="secondary" size="sm">
            Search
          </Button>
        </form>
        <Button variant="ghost" size="icon" onClick={toggleTheme} aria-label="Toggle theme">
          {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </Button>
        <Button variant="ghost" size="icon" onClick={toggleChat} aria-label="Toggle Hin">
          {chatOpen ? <PanelRightClose className="h-4 w-4" /> : <PanelRightOpen className="h-4 w-4" />}
        </Button>
        <Link href="/login">
          <Button variant="ghost" size="icon" aria-label="Account">
            <User className="h-4 w-4" />
          </Button>
        </Link>
      </div>
      {(stream || streaming) && (
        <div className="border-t border-zinc-800 bg-zinc-900/80 px-4 py-2 text-sm text-zinc-300">
          <div className="mb-1 text-xs font-semibold text-amber-500">AI answer</div>
          <p className="whitespace-pre-wrap">{stream}{streaming ? "▍" : ""}</p>
        </div>
      )}
    </header>
  );
}
