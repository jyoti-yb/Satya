import React from "react";

interface PageHeaderProps {
  title: string;
  description?: string;
  actions?: React.ReactNode;
  filters?: React.ReactNode;
}

export function PageHeader({
  title,
  description,
  actions,
  filters,
}: PageHeaderProps) {
  return (
    <div className="border-b border-slate-200 pb-5 mb-6 space-y-4">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            {title}
          </h1>
          {description && (
            <p className="text-sm text-slate-500 max-w-2xl leading-relaxed">
              {description}
            </p>
          )}
        </div>
        {actions && (
          <div className="flex items-center gap-3 shrink-0">
            {actions}
          </div>
        )}
      </div>
      {filters && (
        <div className="flex flex-wrap items-center gap-3 pt-2">
          {filters}
        </div>
      )}
    </div>
  );
}
export default PageHeader;
