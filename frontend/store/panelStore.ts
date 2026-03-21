import { create } from "zustand";

type State = {
  navCollapsed: boolean;
  chatOpen: boolean;
  theme: "dark" | "light";
  toggleNav: () => void;
  toggleChat: () => void;
  setChatOpen: (v: boolean) => void;
  toggleTheme: () => void;
};

export const usePanelStore = create<State>((set, get) => ({
  navCollapsed: false,
  chatOpen: true,
  theme: "dark",
  toggleNav: () => set({ navCollapsed: !get().navCollapsed }),
  toggleChat: () => set({ chatOpen: !get().chatOpen }),
  setChatOpen: (chatOpen) => set({ chatOpen }),
  toggleTheme: () => {
    const next = get().theme === "dark" ? "light" : "dark";
    set({ theme: next });
    if (typeof document !== "undefined") {
      document.documentElement.classList.toggle("dark", next === "dark");
    }
  }
}));
