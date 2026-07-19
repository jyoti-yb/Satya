// Presentation helpers + the identity/quality vocabulary (mirrors app/config.py),
// so the seller form offers the same structured attributes the embedding uses.
import type { RiskStatus } from "./api";

export const pct = (risk: number | null | undefined) =>
  risk == null ? null : Math.round(risk * 100);

export function tierOf(risk: number | null | undefined): "low" | "medium" | "high" | "unknown" {
  if (risk == null) return "unknown";
  if (risk >= 0.75) return "high";
  if (risk >= 0.45) return "medium";
  return "low";
}

export function confLevel(tier?: string | null): "high" | "medium" | "low" {
  const t = (tier || "").toLowerCase();
  return t === "high" ? "high" : t === "medium" ? "medium" : "low";
}

// Meesho-style return-risk band. Meesho's Quality page bands sellers Green/Yellow/Red on
// *realised* return rate (after sales); Satya predicts the same band at listing time using
// its own risk tiers, so it reads native to a seller who knows the Supplier Hub.
export interface RiskBand {
  key: "green" | "yellow" | "red" | "unknown";
  label: string;      // seller-facing
  color: string;      // hex for meters/dots
  bg: string;         // tint for chips
  text: string;       // readable on the tint
}
export function riskBand(risk: number | null | undefined): RiskBand {
  const t = tierOf(risk);
  if (t === "low") return { key: "green", label: "Green · low return risk", color: "#16a34a", bg: "#dcfce7", text: "#166534" };
  if (t === "medium") return { key: "yellow", label: "Yellow · watch this", color: "#d97706", bg: "#fef3c7", text: "#92400e" };
  if (t === "high") return { key: "red", label: "Red · high return risk", color: "#dc2626", bg: "#fee2e2", text: "#991b1b" };
  return { key: "unknown", label: "Analysing…", color: "#94a3b8", bg: "#f1f5f9", text: "#475569" };
}

// findings (image<->text contradictions) — seller-facing labels + provenance
export const FINDING_LABEL: Record<string, string> = {
  primary_color: "Colour",
  fabric: "Fabric",
  price: "Price",
  pattern: "Pattern",
};
export function findingSourceLabel(source?: string): string {
  if (source === "ocr") return "Text on image";
  if (source === "self_reported") return "Listing";
  return "Photo"; // zero-shot vision on the image
}

// human labels for the editable quality features the counterfactual flips
export const FEATURE_LABEL: Record<string, string> = {
  fabric_stated: "Fabric disclosure",
  size_chart_complete: "Size chart",
  color_specificity: "Colour naming",
  photo_text_color_match: "Photo–text colour match",
  photo_text_fit_match: "Photo–text fit match",
};

export const ACTION_LABEL: Record<string, string> = {
  APPROVE: "Ready to publish",
  SUGGEST_FIX: "One fix suggested",
  STRONG_FIX: "Fix strongly advised",
  ASK_CLARIFICATION: "Needs one detail",
};

export function actionTone(action?: string | null): "success" | "warning" | "high" | "ai" {
  switch (action) {
    case "APPROVE":
      return "success";
    case "SUGGEST_FIX":
      return "warning";
    case "STRONG_FIX":
      return "high";
    default:
      return "ai";
  }
}

// current listing value shown "before" a fix, in the recommendation card
export function currentValueFor(feature: string, s: RiskStatus): string {
  switch (feature) {
    case "fabric_stated":
      return "Fabric not stated";
    case "size_chart_complete":
      return "No size chart";
    case "color_specificity":
      return "Vague colour";
    case "photo_text_color_match":
      return "Photo colour mismatch";
    case "photo_text_fit_match":
      return "Photo fit mismatch";
    default:
      return "—";
  }
}
export function suggestedValueFor(feature: string): string {
  switch (feature) {
    case "fabric_stated":
      return "Fabric stated";
    case "size_chart_complete":
      return "Full size chart";
    case "color_specificity":
      return "Specific colour name";
    case "photo_text_color_match":
      return "Colour aligned";
    case "photo_text_fit_match":
      return "Fit aligned";
    default:
      return "Fixed";
  }
}

// ----- identity vocabulary (mirrors app/config.py) -----
export const CATEGORIES = [
  "kurti",
  "saree",
  "tshirt",
  "jeans",
  "dress",
  "kids_wear",
  "footwear",
  "accessories",
];
export const PRODUCT_TYPES: Record<string, string[]> = {
  kurti: ["anarkali", "straight", "a_line", "flared", "maternity"],
  saree: ["silk", "cotton", "georgette", "banarasi", "chiffon"],
  tshirt: ["round_neck", "polo", "oversized", "crop", "henley"],
  jeans: ["skinny", "straight", "bootcut", "mom", "jogger"],
  dress: ["bodycon", "maxi", "a_line", "wrap", "shift"],
  kids_wear: ["frock", "romper", "coord_set", "ethnic", "tshirt"],
  footwear: ["flats", "heels", "sneakers", "sandals", "juttis"],
  accessories: ["earrings", "handbag", "scarf", "belt", "watch"],
};
export const GENDERS: Record<string, string> = {
  kurti: "women",
  saree: "women",
  dress: "women",
  tshirt: "unisex",
  jeans: "unisex",
  kids_wear: "kids",
  footwear: "unisex",
  accessories: "unisex",
};
export const FABRICS = ["cotton", "rayon", "georgette", "silk", "polyester", "denim", "linen"];
export const FITS = ["slim", "regular", "loose", "relaxed"];
export const PATTERNS = ["solid", "floral", "printed", "embroidered", "striped"];
export const SLEEVES = ["sleeveless", "short", "three_quarter", "full"];
export const NECKS = ["round", "v_neck", "collar", "boat", "square"];
export const OCCASIONS = ["casual", "festive", "party", "office", "daily"];
export const COLORS = [
  "navy blue",
  "black",
  "maroon",
  "mustard",
  "teal",
  "pink",
  "white",
  "green",
];

export const titleCase = (s: string) =>
  s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
