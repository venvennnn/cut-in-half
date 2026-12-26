export type ReviewAnswer = "safe" | "gap" | "no" | "unsure" | string;

export function crossingSeen(answer: ReviewAnswer): "yes" | "no" | "unclear" {
  if (answer === "no" || answer === "gap") return "no";
  if (answer === "unsure") return "unclear";
  return "yes";
}

export function reviewNotes(answer: ReviewAnswer): string {
  if (answer === "gap") return "gap in the median";
  return answer;
}

export function reviewCsv(rows: Array<{ village: string; answer: string }>): string {
  const header = "name,crossing_seen,notes";
  const body = rows.map((r) => `${r.village},${crossingSeen(r.answer)},${reviewNotes(r.answer)}`).join("\n");
  return header + "\n" + body;
}
