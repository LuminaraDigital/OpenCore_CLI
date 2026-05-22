/**
 * Dev fallback when recharts is not installed. Charts render as placeholders.
 * Replace with: npm install recharts@^2.15.0
 */
import type { CSSProperties, ReactNode } from "react";

type BoxProps = { children?: ReactNode; width?: number | string; height?: number | string };

function Box({ children, width = "100%", height = 200 }: BoxProps) {
  const style: CSSProperties = {
    width,
    height,
    minHeight: typeof height === "number" ? height : 120,
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    border: "1px dashed rgba(212,175,55,0.35)",
    borderRadius: 8,
    color: "var(--text-muted)",
    fontSize: 12,
  };
  return <div style={style}>{children ?? "Chart (install recharts for live data)"}</div>;
}

export const ResponsiveContainer = Box;
export const LineChart = Box;
export const Line = () => null;
export const XAxis = () => null;
export const YAxis = () => null;
export const CartesianGrid = () => null;
export const Tooltip = () => null;
export const Legend = () => null;
