import type { EChartsOption } from "echarts";
import { chartPalette, tokens } from "@/lib/design-tokens";

const axis = {
  axisLine: { lineStyle: { color: tokens.line } },
  axisLabel: { color: tokens.inkSoft },
  splitLine: { lineStyle: { color: tokens.line } },
};

export function horizontalBarOption(
  rows: Array<{ name: string; value: number }>,
  unit: string,
): EChartsOption {
  return {
    color: [tokens.accent],
    tooltip: { trigger: "axis", valueFormatter: (value) => `${value} ${unit}` },
    grid: { left: 160, right: 24, top: 16, bottom: 24 },
    xAxis: { type: "value", name: unit, ...axis },
    yAxis: { type: "category", data: rows.map((row) => row.name), ...axis },
    series: [{ type: "bar", data: rows.map((row) => row.value), barMaxWidth: 18 }],
  };
}

export function stackedBarOption(
  categories: string[],
  series: Array<{ name: string; data: number[] }>,
  unit: string,
): EChartsOption {
  return {
    color: [...chartPalette],
    tooltip: { trigger: "axis" },
    legend: { textStyle: { color: tokens.inkSoft } },
    grid: { left: 48, right: 16, top: 36, bottom: 32 },
    xAxis: { type: "category", data: categories, ...axis },
    yAxis: { type: "value", name: unit, ...axis },
    series: series.map((item) => ({ type: "bar", stack: "total", name: item.name, data: item.data })),
  };
}

export function groupedBarOption(
  categories: string[],
  series: Array<{ name: string; data: number[] }>,
  unit: string,
): EChartsOption {
  return {
    color: [...chartPalette],
    tooltip: { trigger: "axis" },
    legend: { textStyle: { color: tokens.inkSoft } },
    grid: { left: 48, right: 16, top: 36, bottom: 32 },
    xAxis: { type: "category", data: categories, ...axis },
    yAxis: { type: "value", name: unit, ...axis },
    series: series.map((item) => ({ type: "bar", name: item.name, data: item.data, barMaxWidth: 22 })),
  };
}

export function lineOption(categories: string[], values: number[], unit: string): EChartsOption {
  return {
    color: [tokens.accent],
    tooltip: { trigger: "axis", valueFormatter: (value) => `${value} ${unit}` },
    grid: { left: 48, right: 16, top: 24, bottom: 32 },
    xAxis: { type: "category", data: categories, ...axis },
    yAxis: { type: "value", name: unit, minInterval: 1, ...axis },
    series: [{ type: "line", data: values, smooth: false, areaStyle: { opacity: 0.12 } }],
  };
}
