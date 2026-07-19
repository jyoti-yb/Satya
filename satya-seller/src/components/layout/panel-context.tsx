"use client";

import React, { createContext, useContext, useState, useEffect } from "react";
import { usePathname } from "next/navigation";

interface PanelContextType {
  isOpen: boolean;
  setOpen: (open: boolean) => void;
  title: string;
  setTitle: (title: string) => void;
  content: React.ReactNode;
  setContent: (content: React.ReactNode) => void;
  showPanel: (title: string, content: React.ReactNode) => void;
  hidePanel: () => void;
}

const PanelContext = createContext<PanelContextType | undefined>(undefined);

export function PanelProvider({ children }: { children: React.ReactNode }) {
  const [isOpen, setOpen] = useState(false);
  const [title, setTitle] = useState("SATYA Analysis");
  const [content, setContent] = useState<React.ReactNode>(null);
  const pathname = usePathname();

  // Reset panel state on route change to prevent panel sticking from a previous page
  useEffect(() => {
    setOpen(false);
    setContent(null);
  }, [pathname]);

  const showPanel = (newTitle: string, newContent: React.ReactNode) => {
    setTitle(newTitle);
    setContent(newContent);
    setOpen(true);
  };

  const hidePanel = () => {
    setOpen(false);
  };

  return (
    <PanelContext.Provider
      value={{
        isOpen,
        setOpen,
        title,
        setTitle,
        content,
        setContent,
        showPanel,
        hidePanel,
      }}
    >
      {children}
    </PanelContext.Provider>
  );
}

export function useRightPanel() {
  const context = useContext(PanelContext);
  if (context === undefined) {
    throw new Error("useRightPanel must be used within a PanelProvider");
  }
  return context;
}
