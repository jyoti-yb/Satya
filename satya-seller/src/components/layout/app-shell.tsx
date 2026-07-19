"use client";

import React, { useState } from "react";
import TopNav from "./top-nav";
import LeftSidebar from "./left-sidebar";
import RightContextPanel from "./right-context-panel";
import Breadcrumbs from "./breadcrumbs";
import { useRightPanel } from "./panel-context";
import { cn } from "@/lib/utils";

interface AppShellProps {
  children: React.ReactNode;
  role: "seller" | "admin";
}

export default function AppShell({ children, role }: AppShellProps) {
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const { isOpen: isRightPanelOpen } = useRightPanel();

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col antialiased">
      {/* Top Fixed Navigation */}
      <TopNav />

      <div className="flex flex-1 pt-16">
        {/* Left Fixed Sidebar */}
        <LeftSidebar
          isCollapsed={isSidebarCollapsed}
          setIsCollapsed={setIsSidebarCollapsed}
          role={role}
        />

        {/* Main Workspace Layout */}
        <main
          className={cn(
            "flex-1 flex flex-col min-w-0 transition-all duration-300",
            isSidebarCollapsed ? "pl-16" : "pl-64",
            // Reserve space for Right Panel on wide screens to prevent workflow obstruction
            isRightPanelOpen ? "xl:pr-[400px]" : "pr-0"
          )}
        >
          {/* Central Centered Content Area */}
          <div className="w-full max-w-[1440px] mx-auto p-4 sm:p-6 lg:p-8 flex-1 flex flex-col">
            <Breadcrumbs />
            {children}
          </div>
        </main>

        {/* Right Collapsible AI Context Drawer */}
        <RightContextPanel />
      </div>
    </div>
  );
}
