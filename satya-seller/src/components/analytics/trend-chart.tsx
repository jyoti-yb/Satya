import React from "react";
import { cn } from "@/lib/utils";

interface TrendChartProps {
  data: number[];
  labels: string[];
  height?: number;
  className?: string;
}

export function TrendChart({ data, labels, height = 140, className }: TrendChartProps) {
  const max = Math.max(...data, 10);
  const min = Math.min(...data, 0);
  const range = max - min;

  // Compute SVG viewBox coordinates
  const width = 500;
  const paddingLeft = 30;
  const paddingRight = 10;
  const paddingTop = 15;
  const paddingBottom = 20;

  const chartWidth = width - paddingLeft - paddingRight;
  const chartHeight = height - paddingTop - paddingBottom;

  const points = data.map((val, idx) => {
    const x = paddingLeft + (idx / (data.length - 1)) * chartWidth;
    const ratio = range > 0 ? (val - min) / range : 0.5;
    const y = paddingTop + chartHeight - ratio * chartHeight;
    return { x, y, value: val };
  });

  const pathD = points.reduce((acc, p, idx) => {
    return acc + `${idx === 0 ? "M" : "L"} ${p.x} ${p.y} `;
  }, "");

  // Area under path
  const areaD =
    points.length > 0
      ? pathD +
        `L ${points[points.length - 1].x} ${paddingTop + chartHeight} L ${points[0].x} ${
          paddingTop + chartHeight
        } Z`
      : "";

  return (
    <div className={cn("p-4 border border-slate-200 bg-white rounded-xl space-y-3", className)}>
      <div className="flex justify-between items-center text-[10px] font-bold text-slate-400 uppercase tracking-wider">
        <span>Performance trend</span>
        <span>Accuracy interval</span>
      </div>

      <div style={{ height }} className="w-full relative">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-full overflow-visible">
          <defs>
            <linearGradient id="area-grad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#6366f1" stopOpacity="0.25" />
              <stop offset="100%" stopColor="#6366f1" stopOpacity="0.0" />
            </linearGradient>
          </defs>

          {/* Grid lines */}
          {[0, 0.25, 0.5, 0.75, 1].map((r, i) => {
            const y = paddingTop + r * chartHeight;
            const gridVal = Math.round(max - r * range);
            return (
              <g key={i} className="opacity-40">
                <line
                  x1={paddingLeft}
                  y1={y}
                  x2={width - paddingRight}
                  y2={y}
                  stroke="#cbd5e1"
                  strokeWidth="0.75"
                  strokeDasharray="4 4"
                />
                <text
                  x={paddingLeft - 6}
                  y={y + 3}
                  textAnchor="end"
                  className="font-mono text-[8px] fill-slate-400"
                >
                  {gridVal}
                </text>
              </g>
            );
          })}

          {/* Area fill */}
          {areaD && <path d={areaD} fill="url(#area-grad)" />}

          {/* Line path */}
          {pathD && (
            <path
              d={pathD}
              fill="none"
              stroke="#6366f1"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          )}

          {/* Point markers */}
          {points.map((p, idx) => (
            <g key={idx} className="group cursor-pointer">
              <circle
                cx={p.x}
                cy={p.y}
                r="4"
                fill="#ffffff"
                stroke="#6366f1"
                strokeWidth="2"
                className="transition-all hover:r-5"
              />
              <circle cx={p.x} cy={p.y} r="8" fill="transparent" />
            </g>
          ))}

          {/* X axis labels */}
          {labels.map((lbl, idx) => {
            const x = paddingLeft + (idx / (labels.length - 1)) * chartWidth;
            return (
              <text
                key={idx}
                x={x}
                y={height - 4}
                textAnchor="middle"
                className="font-semibold text-[8px] fill-slate-400"
              >
                {lbl}
              </text>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
export default TrendChart;
