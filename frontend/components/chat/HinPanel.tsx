"use client";

import { Mic, Send } from "lucide-react";
import { useCallback, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { useVoice } from "@/hooks/useVoice";
import { apiPost } from "@/lib/api";
import { useChatStore } from "@/store/chatStore";
import { usePanelStore } from "@/store/panelStore";
import { cn } from "@/lib/utils";

export function HinPanel() {
  const { chatOpen, setChatOpen } = usePanelStore();
  const messages = useChatStore((s) => s.messages);
  const started = useChatStore((s) => s.started);
  const setStarted = useChatStore((s) => s.setStarted);
  const appendUser = useChatStore((s) => s.appendUser);
  const appendAssistant = useChatStore((s) => s.appendAssistant);
  const reset = useChatStore((s) => s.reset);
  const [input, setInput] = useState("");

  const send = useCallback(
    async (text?: string) => {
      const msg = (text ?? input).trim();
      if (!msg) return;
      setInput("");
      if (!useChatStore.getState().started) setStarted(true);
      const prior = useChatStore.getState().messages.map((m) => ({ role: m.role, content: m.content }));
      appendUser(msg);
      try {
        const res = await apiPost<{ assistant: string; snippets: unknown[] }>("/api/chat", {
          message: msg,
          history: prior
        });
        appendAssistant(res.assistant, res.snippets);
      } catch {
        appendAssistant("Could not reach Hin. Check the API.", []);
      }
    },
    [appendAssistant, appendUser, input, setStarted]
  );

  const onVoice = useCallback(
    (t: string) => {
      setInput(t);
      void send(t);
    },
    [send]
  );

  const { listening, start, supported } = useVoice(onVoice);

  if (!chatOpen) {
    return (
      <button
        type="button"
        onClick={() => setChatOpen(true)}
        className="fixed right-0 top-1/2 z-30 -translate-y-1/2 rounded-l-md border border-zinc-800 bg-zinc-900 px-1 py-6 text-xs text-amber-500 shadow-lg"
      >
        Hin
      </button>
    );
  }

  return (
    <aside className="flex w-[min(100%,380px)] shrink-0 flex-col border-l border-zinc-800 bg-zinc-950">
      <div className="flex h-14 items-center justify-between border-b border-zinc-800 px-3">
        <div className="font-semibold text-amber-500">Hin</div>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => {
            reset();
            setChatOpen(false);
          }}
        >
          Close
        </Button>
      </div>
      {!started ? (
        <div className="flex flex-1 flex-col items-center justify-center gap-3 p-4 text-center text-sm text-zinc-400">
          <p>Ask questions grounded in your Seithi news index.</p>
          <Button onClick={() => setStarted(true)}>Start Chatting</Button>
        </div>
      ) : (
        <>
          <ScrollArea className="h-[calc(100vh-8rem)] p-3">
            <div className="space-y-3 pr-2">
              {messages.map((m, i) => (
                <div
                  key={i}
                  className={cn(
                    "max-w-[95%] rounded-lg px-3 py-2 text-sm",
                    m.role === "user" ? "ml-auto bg-amber-500/20 text-zinc-100" : "mr-auto bg-zinc-900 text-zinc-200"
                  )}
                >
                  <div className="whitespace-pre-wrap">{m.content}</div>
                  {m.snippets && Array.isArray(m.snippets) && m.snippets.length ? (
                    <div className="mt-2 space-y-2 border-t border-zinc-800 pt-2">
                      {(m.snippets as { title?: string; gist?: string; url?: string }[]).map((s, j) => (
                        <a
                          key={j}
                          href={s.url || "#"}
                          target="_blank"
                          rel="noreferrer"
                          className="block rounded-md border border-zinc-800 bg-zinc-950 p-2 text-xs hover:border-amber-600/50"
                        >
                          <div className="font-medium text-amber-400">{s.title}</div>
                          <div className="text-zinc-400">{s.gist}</div>
                        </a>
                      ))}
                    </div>
                  ) : null}
                </div>
              ))}
            </div>
          </ScrollArea>
          <div className="flex items-center gap-2 border-t border-zinc-800 p-2">
            {supported ? (
              <button
                type="button"
                onClick={() => start()}
                className={cn(
                  "flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-zinc-700 text-zinc-400",
                  listening && "animate-pulseRing border-red-500 text-red-400"
                )}
                aria-label="Voice"
              >
                <Mic className="h-4 w-4" />
              </button>
            ) : null}
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Message Hin…"
              onKeyDown={(e) => e.key === "Enter" && void send()}
            />
            <Button size="icon" variant="secondary" onClick={() => void send()} aria-label="Send">
              <Send className="h-4 w-4" />
            </Button>
          </div>
        </>
      )}
    </aside>
  );
}
