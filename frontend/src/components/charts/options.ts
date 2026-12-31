import type { EChartsOption } from "echarts";
import { chartPalette, tokens } from "@/lib/design-tokens";

const axis = {
  axisLine: { lineStyle: { color: tokens.line } },
  axisLabel: { color: tokens.inkSoft },
  splitLine: { lineStyle: { color: tokens.line } },
};

const tooltip = {
  backgroundColor: tokens.boardDeep,
  borderColor: tokens.line,
  textStyle: { color: tokens.ink, fontFamily: "Atkinson Hyperlegible, sans-serif" },
  extraCssText: "border-radius:2px;box-shadow:0 12px 32px -20px rgba(0,0,0,0.85);",
  transitionDuration: 0.18,
};

const legend = {
  textStyle: { color: tokens.inkSoft },
  selectedMode: true,
  inactiveColor: tokens.muted,
  icon: "roundRect",
};

const emphasis = { focus: "series" as const, blurScope: "coordinateSystem" as const };

export function horizontalBarOption(
  rows: Array<{ name: string; value: number }>,
  unit: string,
): EChartsOption {
  return {
    color: [tokens.accent],
    tooltip: { trigger: "axis", valueFormatter: (value) => `${value} ${unit}`, ...tooltip },
    grid: { left: 160, right: 24, top: 16, bottom: 24 },
    xAxis: { type: "value", name: unit, ...axis },
    yAxis: { type: "category", data: rows.map((row) => row.name), ...axis },
    series: [
      {
        type: "bar",
        data: rows.map((row) => ({ name: row.name, value: row.value })),
        barMaxWidth: 18,
        emphasis,
      },
    ],
  };
}

export function stackedBarOption(
  categories: string[],
  series: Array<{ name: string; data: number[] }>,
  unit: string,
): EChartsOption {
  return {
    color: [...chartPalette],
    tooltip: { trigger: "axis", ...tooltip },
    legend,
    grid: { left: 48, right: 16, top: 36, bottom: 32 },
    xAxis: { type: "category", data: categories, ...axis },
    yAxis: { type: "value", name: unit, ...axis },
    series: series.map((item) => ({
      type: "bar",
      stack: "total",
      name: item.name,
      data: item.data,
      emphasis,
    })),
  };
}

export function groupedBarOption(
  categories: string[],
  series: Array<{ name: string; data: number[] }>,
  unit: string,
): EChartsOption {
  return {
    color: [...chartPalette],
    tooltip: { trigger: "axis", ...tooltip },
    legend,
    grid: { left: 48, right: 16, top: 36, bottom: 32 },
    xAxis: { type: "category", data: categories, ...axis },
    yAxis: { type: "value", name: unit, ...axis },
    series: series.map((item) => ({
      type: "bar",
      name: item.name,
      data: item.data,
      barMaxWidth: 22,
      emphasis,
    })),
  };
}

export function lineOption(
  categories: string[],
  values: number[],
  unit: string,
  rangeSelect = false,
): EChartsOption {
  return {
    color: [tokens.accent],
    tooltip: {
      trigger: "axis",
      valueFormatter: (value) => `${value} ${unit}`,
      axisPointer: { type: "line", lineStyle: { color: tokens.accent, opacity: 0.45 } },
      ...tooltip,
    },
    grid: { left: 48, right: 16, top: 24, bottom: rangeSelect ? 52 : 32 },
    xAxis: { type: "category", data: categories, ...axis },
    yAxis: { type: "value", name: unit, minInterval: 1, ...axis },
    dataZoom: rangeSelect
      ? [
          { type: "inside", xAxisIndex: 0, filterMode: "none" },
          {
            type: "slider",
            xAxisIndex: 0,
            height: 16,
            bottom: 8,
            borderColor: tokens.line,
            fillerColor: "rgba(240, 212, 119, 0.18)",
            handleStyle: { color: tokens.accent },
            textStyle: { color: tokens.inkSoft },
            dataBackground: { lineStyle: { color: tokens.line }, areaStyle: { color: "rgba(244,240,228,0.06)" } },
          },
        ]
      : undefined,
    series: [
      {
        type: "line",
        data: values.map((value, index) => ({ value, name: categories[index] })),
        smooth: false,
        areaStyle: { opacity: 0.12 },
        emphasis,
      },
    ],
  };
}

export function chartCategories(option: EChartsOption | null): string[] {
  if (!option) {
    return [];
  }
  const yAxis = option.yAxis;
  const xAxis = option.xAxis;
  const read = (axisValue: unknown): string[] => {
    if (!axisValue || typeof axisValue !== "object") {
      return [];
    }
    const data = Array.isArray(axisValue) ? (axisValue[0] as { data?: unknown })?.data : (axisValue as { data?: unknown }).data;
    return Array.isArray(data) ? data.filter((item): item is string => typeof item === "string") : [];
  };
  const fromY = read(yAxis);
  if (fromY.length > 0) {
    return fromY;
  }
  return read(xAxis);
}
