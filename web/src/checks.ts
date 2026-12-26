export const STORE = "cut-in-half-checks";

export type SavedCheck = {
  village: string;
  answer: string;
  kind?: string;
  saved_at: string;
};

type CutRow = Array<string | number | boolean | null>;

export function readChecks(): Record<string, SavedCheck> {
  try {
    return JSON.parse(localStorage.getItem(STORE) || "{}");
  } catch {
    return {};
  }
}

/** Villages a crossing at this village's site serves. The planner places that crossing at the end of the stretch. */
export function villagesForSite(cut: CutRow[], sel: number): number[] {
  const km = Number(cut[sel][12]);
  return cut
    .map((_, i) => i)
    .filter((i) => Number(cut[i][11]) - 1e-9 <= km && km <= Number(cut[i][12]) + 1e-9);
}

export function safeSkip(cut: CutRow[], checks: Record<string, SavedCheck>): number[] {
  const skip = new Set<number>();
  cut.forEach((row, i) => {
    if (checks[String(row[0])]?.answer === "safe") {
      villagesForSite(cut, i).forEach((j) => skip.add(j));
    }
  });
  return [...skip];
}

export function freedVillages(
  plan: (k: number, skip: number[]) => Array<{ m: number[] }>,
  skip: number[],
  k = 10,
): number[] {
  const before = new Set(plan(k, []).flatMap((s) => s.m));
  return plan(k, skip)
    .flatMap((s) => s.m)
    .filter((i) => !before.has(i));
}
