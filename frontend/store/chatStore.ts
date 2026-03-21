import { create } from "zustand";

export type ChatMsg = { role: "user" | "assistant"; content: string; snippets?: unknown[] };

type State = {
  messages: ChatMsg[];
  started: boolean;
  appendUser: (content: string) => void;
  appendAssistant: (content: string, snippets?: unknown[]) => void;
  reset: () => void;
  setStarted: (v: boolean) => void;
};

export const useChatStore = create<State>((set) => ({
  messages: [],
  started: false,
  appendUser: (content) =>
    set((s) => ({ messages: [...s.messages, { role: "user", content }] })),
  appendAssistant: (content, snippets) =>
    set((s) => ({ messages: [...s.messages, { role: "assistant", content, snippets }] })),
  reset: () => set({ messages: [], started: false }),
  setStarted: (started) => set({ started })
}));
