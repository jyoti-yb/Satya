"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ChevronRight, Home } from "lucide-react";
import { cn } from "@/lib/utils";

export default function Breadcrumbs() {
  const pathname = usePathname();

  if (pathname === "/" || pathname === "/login" || pathname === "/register") {
    return null;
  }

  // Split paths and remove empty segments
  const segments = pathname.split("/").filter(Boolean);

  const formatSegment = (str: string) => {
    // If it's a dynamic ID (typically numbers or alphanumeric string starting with MSH)
    if (str.match(/^[0-9]+$/) || str.startsWith("MSH-") || str.length > 15) {
      return `Item #${str}`;
    }
    // Standard capitalization
    return decodeURIComponent(str)
      .replace(/-/g, " ")
      .replace(/\b\w/g, (char) => char.toUpperCase());
  };

  return (
    <nav className="flex items-center gap-1 text-[11px] font-semibold text-slate-400 mb-4 select-none" aria-label="Breadcrumbs">
      <Link
        href="/"
        className="flex items-center gap-1 hover:text-slate-600 transition-colors"
      >
        <Home className="w-3.5 h-3.5" />
        <span>Market</span>
      </Link>

      {segments.map((segment, index) => {
        const url = `/${segments.slice(0, index + 1).join("/")}`;
        const isLast = index === segments.length - 1;

        return (
          <React.Fragment key={url}>
            <ChevronRight className="w-3 h-3 text-slate-300" />
            {isLast ? (
              <span className="text-slate-600 font-bold">
                {formatSegment(segment)}
              </span>
            ) : (
              <Link
                href={url}
                className="hover:text-slate-600 transition-colors capitalize"
              >
                {formatSegment(segment)}
              </Link>
            )}
          </React.Fragment>
        );
      })}
    </nav>
  );
}
