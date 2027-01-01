export const tokens = {
  board: "#19281f",
  boardDeep: "#131f18",
  surface: "#1d2e24",
  elevated: "#24382c",
  paper: "#cdb18a",
  paperInk: "#2b2620",
  ink: "#f4f0e4",
  inkSoft: "rgba(244, 240, 228, 0.72)",
  muted: "rgba(244, 240, 228, 0.38)",
  line: "rgba(244, 240, 228, 0.2)",
  accent: "#f0d477",
  accentHover: "#f1d489",
  success: "#a8d9b4",
  warning: "#f0d477",
  danger: "#f3b792",
  info: "#9dc3dd",
  pink: "#eaa9b4",
  noteInk: "#33291f",
} as const;

export const chartPalette = [
  tokens.accent,
  tokens.success,
  tokens.info,
  tokens.danger,
  tokens.pink,
  tokens.inkSoft,
] as const;
