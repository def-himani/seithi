"use client";

import { HinPanel } from "@/components/chat/HinPanel";
import { LeftNav } from "@/components/layout/LeftNav";
import { TopBar } from "@/components/layout/TopBar";

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col bg-zinc-950 text-zinc-100">
      <TopBar />
      <div className="flex min-h-0 flex-1">
        <LeftNav />
        <main className="min-w-0 flex-1 overflow-y-auto">{children}</main>
        <HinPanel />
      </div>
    </div>
  );
}
