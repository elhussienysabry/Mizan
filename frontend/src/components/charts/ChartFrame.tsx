import { useEffect, useMemo, useRef, useState } from "react";
import type { ECharts, EChartsOption } from "echarts";
import { AnimatePresence, motion } from "motion/react";
import { chartCategories } from "@/components/charts/options";
import { useInsideStagger } from "@/components/ui/stagger-context";
import { EmptyState, LoadingState } from "@/components/ui/states";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { tokens } from "@/lib/design-tokens";
import { cardVariants, loadingVariants, motionTiming, transitionFor } from "@/lib/motion";

type DateZoom = { start?: number; end?: number; batch?: Array<{ start?: number; end?: number }> };

function categoriesFromChart(chart: ECharts): string[] {
  const option = chart.getOption() as { xAxis?: Array<{ data?: unknown }> };
  const data = option.xAxis?.[0]?.data;
  return Array.isArray(data) ? data.filter((item): item is string => typeof item === "string") : [];
}

export function ChartFrame({
  title,
  option,
  loading,
  empty,
  emptyTitle = "No chart data for this view",
  height = 280,
  onSelect,
  onDateRange,
  selectLabel,
  activeName,
}: {
  title: string;
  option: EChartsOption | null;
  loading?: boolean;
  empty?: boolean;
  emptyTitle?: string;
  height?: number;
  onSelect?: (name: string) => void;
  onDateRange?: (from: string, to: string) => void;
  selectLabel?: (name: string) => string;
  activeName?: string;
}) {
  const chartRef = useRef<ECharts | null>(null);
  const selectRef = useRef(onSelect);
  const rangeRef = useRef(onDateRange);
  const reduced = usePrefersReducedMotion();
  const staggered = useInsideStagger();
  const [chartNode, setChartNode] = useState<HTMLDivElement | null>(null);
  const [legendSelection, setLegendSelection] = useState<Record<string, boolean> | null>(null);
  const categories = useMemo(() => chartCategories(option), [option]);
  const visible = !loading && !empty && Boolean(option);

  useEffect(() => {
    selectRef.current = onSelect;
  }, [onSelect]);

  useEffect(() => {
    rangeRef.current = onDateRange;
  }, [onDateRange]);

  useEffect(() => {
    if (!visible || !chartNode || !option) {
      chartRef.current?.dispose();
      chartRef.current = null;
      return;
    }
    let cancelled = false;
    let rangeTimer = 0;
    void import("echarts")
      .then(({ init }) => {
        if (cancelled || !chartNode) {
          return;
        }
        if (!chartRef.current) {
          chartRef.current = init(chartNode, undefined, { renderer: "canvas" });
          chartRef.current.on("click", (event) => {
            const name = typeof event.name === "string" ? event.name : "";
            if (name) {
              selectRef.current?.(name);
            }
          });
          chartRef.current.on("legendselectchanged", (event) => {
            const selected = (event as { selected?: Record<string, boolean> }).selected;
            if (selected) {
              setLegendSelection(selected);
            }
          });
          chartRef.current.on("datazoom", (event) => {
            const chart = chartRef.current;
            const range = rangeRef.current;
            if (!chart || !range) {
              return;
            }
            window.clearTimeout(rangeTimer);
            rangeTimer = window.setTimeout(() => {
              const dates = categoriesFromChart(chart);
              if (dates.length === 0) {
                return;
              }
              const zoom = event as DateZoom;
              const startPct = zoom.batch?.[0]?.start ?? zoom.start ?? 0;
              const endPct = zoom.batch?.[0]?.end ?? zoom.end ?? 100;
              const last = Math.max(dates.length - 1, 0);
              const startIndex = Math.round((startPct / 100) * last);
              const endIndex = Math.round((endPct / 100) * last);
              const from = dates[Math.min(startIndex, endIndex)];
              const to = dates[Math.max(startIndex, endIndex)];
              if (from && to) {
                range(from, to);
              }
            }, 180);
          });
        }
        chartRef.current.setOption(
          {
            backgroundColor: "transparent",
            animation: !reduced,
            animationDuration: reduced ? 0 : 420,
            animationDurationUpdate: reduced ? 0 : 320,
            textStyle: { color: tokens.ink, fontFamily: "Atkinson Hyperlegible, sans-serif" },
            ...option,
          },
          { notMerge: true },
        );
        chartRef.current.resize();
      })
      .catch(() => {
        chartRef.current = null;
      });
    const onResize = () => chartRef.current?.resize();
    window.addEventListener("resize", onResize);
    return () => {
      cancelled = true;
      window.clearTimeout(rangeTimer);
      window.removeEventListener("resize", onResize);
    };
  }, [option, visible, reduced, chartNode]);

  useEffect(() => {
    return () => {
      chartRef.current?.dispose();
      chartRef.current = null;
    };
  }, []);

  const hiddenSeries = legendSelection
    ? Object.entries(legendSelection)
        .filter(([, selected]) => !selected)
        .map(([name]) => name)
    : [];

  return (
    <motion.section
      className="surface-card rounded-[2px] border border-line/80 bg-[rgb(244_240_228_/_0.043)] p-4 shadow-[var(--shadow-soft)]"
      variants={cardVariants}
      initial={staggered || reduced ? false : "initial"}
      animate="animate"
      transition={transitionFor(reduced, motionTiming.collapse)}
    >
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <h3 className="font-display text-base font-semibold">{title}</h3>
        {hiddenSeries.length > 0 ? (
          <p className="text-xs text-ink-soft">Hidden series: {hiddenSeries.join(", ")}</p>
        ) : null}
      </div>
      <AnimatePresence mode="wait">
        {loading ? (
          <motion.div
            key="loading"
            variants={loadingVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={transitionFor(reduced, motionTiming.control)}
          >
            <LoadingState label={`Loading ${title}`} />
          </motion.div>
        ) : null}
        {!loading && empty ? (
          <motion.div
            key="empty"
            variants={loadingVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={transitionFor(reduced, motionTiming.control)}
          >
            <EmptyState title={emptyTitle} />
          </motion.div>
        ) : null}
        {visible ? (
          <motion.div
            key="chart"
            variants={loadingVariants}
            initial={reduced ? false : "initial"}
            animate="animate"
            exit="exit"
            transition={transitionFor(reduced, motionTiming.control)}
          >
            <div ref={setChartNode} style={{ height }} role="img" aria-label={title} />
            {onSelect && categories.length > 0 ? (
              <div className="mt-3 flex flex-wrap gap-1.5" role="group" aria-label={`Filter ${title}`}>
                {categories.map((name) => {
                  const selected = activeName === name;
                  return (
                    <button
                      key={name}
                      type="button"
                      className={
                        selected
                          ? "rounded-[2px] border border-accent bg-accent/15 px-2 py-1 text-xs text-ink"
                          : "rounded-[2px] border border-line px-2 py-1 text-xs text-ink-soft transition-colors duration-150 hover:border-accent/50 hover:text-ink"
                      }
                      aria-pressed={selected}
                      onClick={() => onSelect(name)}
                    >
                      {selectLabel ? selectLabel(name) : name}
                    </button>
                  );
                })}
              </div>
            ) : null}
            {onDateRange ? (
              <p className="mt-2 text-xs text-ink-soft">
                Drag the range control to apply the existing from/to date filters.
              </p>
            ) : null}
          </motion.div>
        ) : null}
      </AnimatePresence>
    </motion.section>
  );
}
