import type { CSSProperties } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer } from "recharts";
import ChartDataTable from "../ChartDataTable/ChartDataTable";
import styles from "./TimeSeriesBarChart.module.css";

export type Range = "day" | "week" | "month";

export interface DataPoint {
  date: string; // YYYY-MM-DD
  count: number;
}

interface Props {
  title: string;
  data?: DataPoint[];
  range: Range;
  onRangeChange: (range: Range) => void;
  loading?: boolean;
  error?: boolean;
  onRetry?: () => void;
  color?: string;
  height?: number;
}

const RANGES: Record<Range, string> = { day: "Daily", week: "Weekly", month: "Monthly" };

const formatDate = (iso: string, range: Range): string =>
  new Date(iso).toLocaleDateString("en-US", {
    timeZone: "UTC",
    month: "short",
    ...(range === "month" ? { year: "2-digit" } : { day: "numeric" }),
  });

export default function TimeSeriesBarChart({
  title, data = [], range, onRangeChange, loading = false, error = false, onRetry, color, height = 320,
}: Props) {
  const style = color ? ({ "--accent": color } as CSSProperties) : undefined;

  return (
    <section className={styles.card} style={style}>
      <h2>{title}</h2>
      <div className={styles.toggle}>
        {(Object.keys(RANGES) as Range[]).map((key) => (
          <button
            key={key}
            type="button"
            className={styles.button}
            aria-pressed={range === key}
            onClick={() => onRangeChange(key)}
          >
            {RANGES[key]}
          </button>
        ))}
      </div>

      {loading && <p role="status">Loading…</p>}
      {error && <div><p role="alert">Couldn’t load {title.toLowerCase()}.</p>{onRetry && <button type="button" className={styles.button} onClick={onRetry}>Retry</button>}</div>}
      {!loading && !error && data.length === 0 && <p>No data yet.</p>}
      {!loading && !error && data.length > 0 && (
        <>
          <ResponsiveContainer width="100%" height={height}>
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="date" tickFormatter={(d) => formatDate(String(d), range)} />
              <YAxis allowDecimals={false} />
              <Tooltip labelFormatter={(d) => formatDate(String(d), range)} />
              <Bar dataKey="count" name={title} fill="var(--accent)" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
          <ChartDataTable label={title} firstColumn="Date" rows={data.map((point) => ({ label: point.date, count: point.count }))} />
        </>
      )}
    </section>
  );
}