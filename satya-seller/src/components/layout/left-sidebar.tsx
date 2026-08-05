"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Package,
  Sparkles,
  BarChart3,
  Users,
  Database,
  Shield,
  ChevronLeft,
  ChevronRight,
  MessageCircle,
  LifeBuoy,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useT } from "@/lib/i18n";

interface LeftSidebarProps {
  isCollapsed: boolean;
  setIsCollapsed: (collapsed: boolean) => void;
  role: "seller" | "admin";
}

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: string;
  isAi?: boolean;
}

export default function LeftSidebar({
  isCollapsed,
  setIsCollapsed,
  role,
}: LeftSidebarProps) {
  const pathname = usePathname();
  const t = useT();

  // Define navigation lists for each role
  const navItems: Record<typeof role, NavItem[]> = {
    seller: [
      { label: t("nav.dashboard"), href: "/seller", icon: LayoutDashboard },
      { label: t("nav.catalog"), href: "/seller/products", icon: Package },
      { label: t("nav.analyze"), href: "/seller/products/new", icon: Sparkles, isAi: true },
      { label: t("nav.assistant"), href: "/seller/assistant", icon: MessageCircle, isAi: true },
      { label: t("nav.support"), href: "/seller/support", icon: LifeBuoy },
    ],
    admin: [
      { label: "Dashboard", href: "/admin", icon: BarChart3 },
      {
        label: "Catalog Intelligence",
        href: "/admin/catalog-intelligence",
        icon: Sparkles,
        isAi: true,
        badge: "Live",
      },
      { label: "Listings Inspector", href: "/admin/listings", icon: Package },
      { label: "Knowledge Explorer", href: "/admin/knowledge", icon: Database, isAi: true },
      { label: "Model Analytics", href: "/admin/analytics", icon: LayoutDashboard },
      { label: "Users Directory", href: "/admin/users", icon: Users },
      { label: "Security & Config", href: "/admin/settings", icon: Shield },
    ],
  };

  const items = navItems[role] || [];

  return (
    <aside
      className={cn(
        "fixed left-0 top-16 bottom-0 z-30 flex flex-col border-r border-slate-200 bg-slate-900 text-slate-300 transition-all duration-300",
        isCollapsed ? "w-16" : "w-64"
      )}
      aria-label="Sidebar Navigation"
    >
      {/* Navigation List */}
      <nav className="flex-1 space-y-1.5 px-3 py-4 overflow-y-auto">
        {items.map((item) => {
          const isActive = pathname === item.href;
          const Icon = item.icon;

          return (
            <Link
              key={item.href}
              href={item.href}
              title={isCollapsed ? item.label : undefined}
              className={cn(
                "group flex items-center gap-3 rounded-lg px-3 py-2.5 text-xs font-semibold tracking-wide transition-all duration-200 relative cursor-pointer",
                isActive
                  ? item.isAi
                    ? "bg-indigo-600 text-white shadow-xs shadow-indigo-500/20"
                    : "bg-primary text-white shadow-xs shadow-primary/20"
                  : item.isAi
                    ? "text-indigo-300 hover:bg-slate-800 hover:text-white"
                    : "text-slate-400 hover:bg-slate-800 hover:text-white"
              )}
            >
              <Icon
                className={cn(
                  "w-4 h-4 shrink-0 transition-transform duration-200 group-hover:scale-105",
                  isActive
                    ? "text-white"
                    : item.isAi
                      ? "text-indigo-400"
                      : "text-slate-400"
                )}
              />

              {!isCollapsed && (
                <span className="flex-1 truncate">{item.label}</span>
              )}

              {/* Badges */}
              {!isCollapsed && item.badge && (
                <span
                  className={cn(
                    "ml-auto text-[9px] px-1.5 py-0.5 rounded-full font-bold select-none",
                    item.isAi
                      ? "bg-indigo-500 text-white"
                      : "bg-primary text-white"
                  )}
                >
                  {item.badge}
                </span>
              )}

              {/* AI Glow Effect for Sidebar Items */}
              {item.isAi && !isActive && (
                <span className="absolute left-0 top-1/4 bottom-1/4 w-0.5 rounded-r bg-indigo-500 shadow-sm opacity-50"></span>
              )}
            </Link>
          );
        })}
      </nav>

      {/* Collapse Toggle Footer Button */}
      <div className="border-t border-slate-800 p-3 flex justify-center">
        <button
          onClick={() => setIsCollapsed(!isCollapsed)}
          className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-800 bg-slate-800/40 text-slate-400 hover:text-white hover:bg-slate-800 transition-all cursor-pointer"
          aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {isCollapsed ? (
            <ChevronRight className="w-4 h-4" />
          ) : (
            <ChevronLeft className="w-4 h-4" />
          )}
        </button>
      </div>
    </aside>
  );
}
