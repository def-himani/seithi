"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BookMarked, Home, PenLine, User2, ChevronsLeft, ChevronsRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { usePanelStore } from "@/store/panelStore";

const links = [
  { href: "/", label: "Feed", icon: Home },
  { href: "/collections", label: "Saved", icon: BookMarked },
  { href: "/create", label: "Create", icon: PenLine },
  { href: "/profile", label: "Profile", icon: User2 }
];

export function LeftNav() {
  const { navCollapsed, toggleNav } = usePanelStore();
  const path = usePathname();

  return (
    <aside
      className={cn(
        "flex shrink-0 flex-col border-r border-zinc-800 bg-zinc-950 transition-[width] duration-200 ease-out",
        navCollapsed ? "w-14" : "w-52"
      )}
    >
      <div className="flex h-14 items-center justify-end border-b border-zinc-800 px-2">
        <Button variant="ghost" size="icon" onClick={toggleNav} aria-label="Toggle nav">
          {navCollapsed ? <ChevronsRight className="h-4 w-4" /> : <ChevronsLeft className="h-4 w-4" />}
        </Button>
      </div>
      <nav className="flex flex-col gap-1 p-2">
        {links.map(({ href, label, icon: Icon }) => {
          const active = path === href || (href !== "/" && path.startsWith(href));
          return (
            <Link key={href} href={href}>
              <div
                className={cn(
                  "flex items-center gap-3 rounded-md px-2 py-2 text-sm transition-colors hover:bg-zinc-900",
                  active && "bg-zinc-900 text-amber-400"
                )}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!navCollapsed ? <span>{label}</span> : null}
              </div>
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
