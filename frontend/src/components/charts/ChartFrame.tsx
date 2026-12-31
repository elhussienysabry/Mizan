import { useEffect, useRef } from "react";
import type { ECharts, EChartsOption } from "echarts";
import { EmptyState, LoadingState } from "@/components/ui/states";
import { tokens } from "@/lib/design-tokens";

export function ChartFrame({
  title,
  option,
  loading,
  empty,
  emptyTitle = "No chart data for this view",
  height = 280,
}: {
  title: string;
  option: EChartsOption | null;
  loading?: boolean;
  empty?: boolean;
  emptyTitle?: string;
  height?: number;
}) {
  const ref = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!ref.current || !option || loading || empty) {
      return;
    }
    let chart: ECharts | null = null;
    let cancelled = false;
    void import("echarts")
      .then(({ init }) => {
        if (cancelled || !ref.current) {
          return;
        }
        chart = init(ref.current, undefined, { renderer: "canvas" });
        chart.setOption({
          backgroundColor: "transparent",
          textStyle: { color: tokens.ink, fontFamily: "Atkinson Hyperlegible, sans-serif" },
          ...option,
        });
      })
      .catch(() => {
        chart = null;
      });
    const onResize = () => chart?.resize();
    window.addEventListener("resize", onResize);
    return () => {
      cancelled = true;
      window.removeEventListener("resize", onResize);
      chart?.dispose();
    };
  }, [option, loading, empty]);

  return (
    <section className="rounded-[2px] border border-dashed border-line bg-[rgb(244_240_228_/_0.043)] p-4">
      <h3 className="mb-3 font-display text-base font-semibold">{title}</h3>
      {loading ? <LoadingState label={`Loading ${title}`} /> : null}
      {!loading && empty ? <EmptyState title={emptyTitle} /> : null}
      {!loading && !empty ? <div ref={ref} style={{ height }} role="img" aria-label={title} /> : null}
    </section>
  );
}
