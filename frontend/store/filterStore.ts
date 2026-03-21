import { create } from "zustand";

export type DatePreset = "today" | "7d" | "30d" | "custom" | "all";

type State = {
  category: string;
  genre: string | null;
  datePreset: DatePreset;
  customFrom: string;
  customTo: string;
  searchQuery: string;
  setCategory: (c: string) => void;
  setGenre: (g: string | null) => void;
  setDatePreset: (d: DatePreset) => void;
  setCustomRange: (from: string, to: string) => void;
  setSearchQuery: (q: string) => void;
};

export const useFilterStore = create<State>((set) => ({
  category: "latest",
  genre: null,
  datePreset: "all",
  customFrom: "",
  customTo: "",
  searchQuery: "",
  setCategory: (category) => set({ category }),
  setGenre: (genre) => set({ genre }),
  setDatePreset: (datePreset) => set({ datePreset }),
  setCustomRange: (customFrom, customTo) => set({ customFrom, customTo }),
  setSearchQuery: (searchQuery) => set({ searchQuery })
}));
