import { useEffect, useMemo, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { loadScene, sceneApi } from "./scene.js";
import { reviewCsv } from "./reviewCsv";
import { STORE, freedVillages, readChecks, safeSkip, villagesForSite, type SavedCheck } from "./checks";

type SiteData = {
  label_not_checked: string;
  length_km: number;
  settlements_within_1km: number;
  people_within_1km: number;
  with_high_school_3km: number;
  headline_villages: number;
  headline_people: number;
  headline_villages_words: string;
  slider_max: number;
  slider_default?: number;
  k_reaches_everyone: number;
  opening_village?: string;
  still_need_villages?: number;
  still_need_people?: number;
  already_served_villages?: number;
  already_served_people?: number;
  underpasses?: Array<{ place: string; km_along_stretch: number; what_is_there: string; photo_date: string; street_view_link: string; villages_served: string; people: number; looked_at_by: string; confirmed_by_person: string }>;
  open_site_notes?: Array<{ km: number; villages: string; note: string }>;
  short_m: number;
  km_note: string;
  credits: string;
  cut: Array<{ name: string; people: number; nearest_m: number; same_side_m: number | null; school: string; uncertain: boolean; lon: number; lat: number; already_served?: boolean }>;
  uncertain: Array<{ name: string; people: number }>;
  compare: Array<{ k: number; our_people: number; biggest_village_people: number; even_spacing_people: number; even_spacing_low?: number; even_spacing_high?: number }>;
  chandeswar: { name: string; nearest_m: number; same_side_m: number | null; school: string; people: number } | null;
  crash: null | {
    reading: string;
    supported: boolean;
    results: Array<{ label: string; n_crashes: number; with_measure: { rate_ratio?: number; ci_low?: number; ci_high?: number; error?: string }; circular_shift: { p: number | null } }>;
  };
  crossings: null | { mapped_points: number; confirmed: number; bend_factor: number };
  stress: null | Array<{ test: string; share_runs_same_top10: number; steady: boolean; reach_share_median?: number; reach_share_p10?: number; reach_share_p90?: number }>;
  sites: null | Array<{ km: number; lon: number; lat: number; villages: string; people: number }>;
  odisha: { headline_villages: number; headline_people: number; length_km: number; with_high_school_3km: number; settlements_within_1km: number };
  demand: null | { label: string; note: string; km: number[]; L0p5: number[]; L1: number[]; L2: number[] };
  demand_model: null | {
    decision: string;
    passed: boolean;
    m4_minus_m2: { mean_diff: number; p05: number; p95: number };
    scores: Record<string, { logpd_sum: number; top20_crash_share: number }>;
    effect_m4: { mean?: number; p05?: number; p95?: number };
    contrast: { mean_diff: number; p05: number; p95: number };
    circular_shift_p: number | null;
    m5_skipped: boolean;
    blocks: null | Array<{ model: string; block: number; logpd_sum: number }>;
  };
};

type Page = "see" | "decide" | "check" | "sure" | "sheet" | "map";

function pageFromHash(): Page {
  const h = location.hash.replace("#", "");
  if (h === "decide" || h === "check" || h === "sure" || h === "sheet" || h === "map") return h;
  return "see";
}

export default function App() {
  const [data, setData] = useState<SiteData | null>(null);
  const [page, setPage] = useState<Page>(pageFromHash);
  const [sel, setSel] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("./data/site.json")
      .then((r) => r.json())
      .then((json: SiteData) => {
        loadScene(json);
        const api = sceneApi();
        const start = api.CUT.findIndex((c) => c[0] === (json.opening_village || "Jankia"));
        setSel(start >= 0 ? start : 0);
        setData(json);
      })
      .catch(() => setError("The site data file did not load."));
  }, []);

  useEffect(() => {
    const onHash = () => setPage(pageFromHash());
    addEventListener("hashchange", onHash);
    return () => removeEventListener("hashchange", onHash);
  }, []);

  if (error) return <p style={{ padding: 24 }}>{error}</p>;
  if (!data) return <p style={{ padding: 24 }}>Loading the count.</p>;

  return (
    <>
      <p className="banner">{data.label_not_checked}</p>
      {page === "see" && <See data={data} sel={sel} setSel={setSel} />}
      {page === "decide" && <Decide data={data} />}
      {page === "check" && <Check data={data} sel={sel} setSel={setSel} />}
      {page === "sure" && <Sure data={data} />}
      {page === "sheet" && <Sheet data={data} sel={sel} />}
      {page === "map" && <MapView data={data} sel={sel} />}
    </>
  );
}

function Nav({ current }: { current: Page }) {
  const item = (id: Page, label: string, dark = false) => (
    <a
      href={`#${id}`}
      aria-current={current === id ? "page" : undefined}
      style={{
        display: "flex",
        alignItems: "center",
        minHeight: 44,
        padding: "0 16px",
        background: current === id ? "#FFD02E" : "transparent",
        color: current === id ? "#16201B" : "#FFFFFF",
        textDecoration: "none",
        fontWeight: 600,
      }}
    >
      {label}
    </a>
  );
  return (
    <nav aria-label="Main" style={{ display: "flex", background: "#16201B", fontWeight: 600, flexWrap: "wrap" }}>
      {item("see", "See")}
      {item("decide", "Decide")}
      {item("check", "Check")}
      {item("sure", "How sure")}
    </nav>
  );
}

function Footer({ data }: { data: SiteData }) {
  return (
    <footer style={{ padding: "34px clamp(18px, 3.6vw, 52px) 42px", background: "#16201B", color: "#E9EFEA", fontSize: 17 }}>
      <p style={{ margin: 0, maxWidth: 980 }}>
        The road, village and school positions are real. The fields, houses and traffic are drawn. {data.label_not_checked} {data.credits} {data.km_note}
      </p>
      <p style={{ margin: "12px 0 0" }}>
        <a href="#sheet" style={{ color: "#FFD02E" }}>Printable sheet</a>
        {" · "}
        <a href="#map" style={{ color: "#FFD02E" }}>Map of this village</a>
      </p>
    </footer>
  );
}

function See({ data, sel, setSel }: { data: SiteData; sel: number; setSel: (n: number) => void }) {
  const box = useRef<HTMLElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [W, setW] = useState(1440);
  const [hero, setHero] = useState({ H: 930, size: 80, topB: 200, botT: 500, V: null as any });
  const api = sceneApi();
  const c = api.CUT[sel];

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const ro = new ResizeObserver(() => {
      const w = Math.round(el.clientWidth);
      if (w) setW(w);
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  useEffect(() => {
    const ph = W < 720;
    const H = ph ? 880 : 930;
    const g = ph ? 30 : 46;
    const big = ph ? Math.round(W * 0.135) : Math.min(142, Math.round(W * 0.093));
    let best: any = null;
    for (const z of [1, 0.88, 0.76, 0.64]) {
      for (const t of [-4, 0, -8, 4, -13, 9, -18, 14, -24, 20, -30, 26]) {
        for (const m of [0.51, 0.46, 0.56]) {
          const size = Math.round(big * z);
          const V = api.view(sel, W, H, ph ? { cx: 0.72, mid: m, fitW: 0.3, up: 0.16, down: 0.165, tilt: t } : { cx: 0.77, mid: m, fitW: 0.27, up: 0.27, down: 0.3, tilt: t });
          const lo = api.roadY(V.R, 0, size * 4.2)[0];
          const hi = api.roadY(V.R, 0, size * 5.5)[1];
          const over = Math.max(0, 84 + size * 1.76 + g - lo) + Math.max(0, hi + g + size * 1.76 + 24 - H);
          if (!best || over < best.over) best = { H, V, size, over, topB: Math.round(ph ? H - 84 - size * 1.76 : H - lo + g), botT: Math.round(ph ? H - size * 1.76 - 30 : hi + g) };
          if (!over) {
            setHero(best);
            return;
          }
        }
      }
    }
    if (best) setHero(best);
  }, [sel, W, data]);

  useEffect(() => {
    if (!canvas.current || !hero.V) return;
    return api.scene(canvas.current, hero.V);
  }, [hero, sel]);

  const f = Math.max(0.62, Math.min(1.12, W / 1280));
  const spread = (13 + 15 * Math.sqrt(Math.min(64, Math.sqrt(c[1]) * 1.05))) * f * 0.86 + 20;
  const cl = (n: number, a: number, b: number) => Math.min(b, Math.max(a, n));
  const tiles = api.CUT.map((row, i) => ({ row, i })).sort((a, b) => b.row[1] - a.row[1]);

  return (
    <div>
      <header style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "4px 28px", padding: "18px clamp(18px, 3.6vw, 52px)", background: "#1F5C3F" }}>
        <a href="#see" style={{ display: "flex", alignItems: "center", minHeight: 44, padding: "0 16px", background: "#16201B", color: "#FFD02E", fontWeight: 800, fontSize: 22, letterSpacing: "-.02em", textDecoration: "none" }}>Cut in Half</a>
        <Nav current="see" />
      </header>
      <section ref={box} style={{ position: "relative", overflow: "hidden", height: hero.H, background: "#1F5C3F", color: "#FFFFFF" }}>
        <canvas ref={canvas} role="img" aria-label={`Aerial drawing. ${c[0]} and ${c[6]} are on opposite sides of NH-16.`} style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }} />
        <h1 style={{ margin: 0, fontWeight: 800, fontSize: hero.size, lineHeight: 0.88, letterSpacing: "-.035em" }}>
          <span style={{ position: "absolute", zIndex: 2, left: "clamp(18px, 3.6vw, 52px)", bottom: hero.topB, textShadow: "0 3px 0 rgba(9,38,27,.55), 0 0 34px rgba(9,38,27,.6)" }}>
            <span style={{ color: "#FFD02E" }}>{api.far(c[9])}</span>
            <br />
            to school.
          </span>
          <span style={{ position: "absolute", zIndex: 2, left: "clamp(18px, 3.6vw, 52px)", top: hero.botT, textShadow: "0 3px 0 rgba(9,38,27,.55), 0 0 34px rgba(9,38,27,.6)" }}>
            One highway
            <br />
            in the way.
          </span>
        </h1>
        {hero.V && (
          <>
            <div style={{ position: "absolute", left: cl(hero.V.v[0], 110, W - 110), top: cl(hero.V.v[1] + spread, 0, hero.H - 76), transform: "translate(-50%, 0)", padding: "7px 13px 8px", background: "#FFFFFF", color: "#16201B", textAlign: "center", lineHeight: 1.15, whiteSpace: "nowrap" }}>
              <strong style={{ fontWeight: 800, fontSize: 21 }}>{c[0]}</strong>
              <br />
              <span style={{ fontSize: 17 }}>{api.num(c[1])} people</span>
            </div>
            <div style={{ position: "absolute", left: cl(hero.V.sc[0], 130, W - 130), top: cl(hero.V.sc[1] - 48 * f, 124, hero.H), transform: "translate(-50%, -100%)", maxWidth: 250, padding: "7px 13px 8px", background: "#FFD02E", color: "#16201B", textAlign: "center", fontWeight: 600, fontSize: 17 }}>
              {c[6]}
            </div>
          </>
        )}
      </section>
      <section style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "24px 56px", padding: "34px clamp(18px, 3.6vw, 52px)", background: "#FFD02E" }}>
        <p style={{ margin: 0, flex: "999 1 480px", maxWidth: 900, fontWeight: 600, fontSize: "clamp(24px, 2.5vw, 35px)", lineHeight: 1.15 }}>
          Stay on their own side, and the nearest high school is {c[10] == null ? "not mapped" : api.far(c[10])} away.
        </p>
        <a href="#decide" style={{ display: "flex", alignItems: "center", minHeight: 64, padding: "0 30px", background: "#16201B", color: "#FFFFFF", fontWeight: 800, fontSize: 22, textDecoration: "none" }}>Reconnect them</a>
      </section>
      {data.uncertain.length > 0 && (
        <p style={{ margin: 0, padding: "16px clamp(18px, 3.6vw, 52px)", background: "#16201B", color: "#FFFFFF" }}>
          {data.uncertain.map((u) => u.name).join(", ")} sit within 50 m of the road, or their high school does. They are left out of the headline until someone checks the side.
        </p>
      )}
      <section style={{ padding: "88px clamp(18px, 3.6vw, 52px) 80px" }}>
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "end", gap: "20px 64px", marginBottom: 48 }}>
          <h2 style={{ margin: 0, flex: "999 1 560px", maxWidth: 900, fontWeight: 800, fontSize: "clamp(50px, 7vw, 100px)", lineHeight: 0.9, letterSpacing: "-.035em" }}>
            {data.headline_villages_words} villages, cut in half.
          </h2>
          <p style={{ margin: 0, flex: "1 1 320px", maxWidth: 430 }}>
            On {data.length_km.toFixed(1)} km of NH-16 in Odisha, {data.with_high_school_3km} villages have a high school within 3 km. For these {data.headline_villages}, home to {api.num(data.headline_people)} people, the nearest high school is across the highway. For {data.still_need_villages ?? data.headline_villages} of them, no safe way across has been found yet. Pick one.
          </p>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(min(150px, 44%), 1fr))", gap: "34px 22px" }}>
          {tiles.map(({ row, i }) => {
            const v = api.view(i, 160, 160, { cx: 0.5, mid: 0.5, fitW: 0.62, up: 0.32, down: 0.32, tilt: -5 });
            const r = "M" + v.R.map((p: number[]) => p.map((n) => n.toFixed(1)).join(" ")).join("L");
            const e = v.R[v.R.length - 1];
            const a = v.R[0];
            return (
              <button key={row[0] + i} className="tile" aria-pressed={i === sel} onClick={() => { setSel(i); box.current?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); }} style={{ display: "block", padding: 0, border: 0, background: "none", color: "#16201B", font: "inherit", textAlign: "left", cursor: "pointer" }}>
                <svg viewBox="0 0 160 160" aria-hidden="true" style={{ display: "block", width: "100%", background: "#1F5C3F", outline: i === sel ? "6px solid #E4572E" : "none" }}>
                  <path d={`${r}L${e[0]} -900L${a[0]} -900Z`} fill="#FFD02E" />
                  <path d={r} fill="none" stroke="#16201B" strokeWidth="17" />
                  <path d={`M${v.v}L${v.k}`} stroke="#FFFFFF" strokeWidth="3.5" strokeDasharray="1 7" strokeLinecap="round" />
                  <path d={`M${v.k}L${v.sc}`} stroke="#16201B" strokeWidth="3.5" strokeDasharray="1 7" strokeLinecap="round" />
                  <rect x={v.sc[0] - 8} y={v.sc[1] - 8} width="16" height="16" fill="#16201B" />
                  <circle cx={v.v[0]} cy={v.v[1]} r={Math.max(5, Math.sqrt(row[1]) / 3.9)} fill="#FFFFFF" />
                </svg>
                <span style={{ display: "block", marginTop: 10, fontWeight: 800, fontSize: 19 }}>{row[0]}</span>
                <span style={{ display: "block", fontSize: 17 }}>{api.far(row[9])}</span>
              </button>
            );
          })}
        </div>
      </section>
      <Missed data={data} />
      <Footer data={data} />
    </div>
  );
}

function Missed({ data }: { data: SiteData }) {
  const api = sceneApi();
  const canvas = useRef<HTMLCanvasElement>(null);
  const sel = api.CUT.findIndex((c) => c[0] === "Chandeswar");
  useEffect(() => {
    if (!canvas.current || sel < 0) return;
    const V = api.view(sel, 720, 360, { cx: 0.52, mid: 0.47, fitW: 0.5, up: 0.2, down: 0.32, tilt: -5 });
    return api.scene(canvas.current, V, { f: 0.9, crossing: V.k });
  }, [sel, data]);
  const groups = data.underpasses || [];
  return (
    <section style={{ padding: "64px clamp(18px, 3.6vw, 52px)", background: "#F4F1E6" }}>
      <h2 style={{ margin: "0 0 16px", fontWeight: 800, fontSize: "clamp(38px, 5vw, 72px)", lineHeight: 0.92, letterSpacing: "-.035em" }}>The map missed it.</h2>
      <p style={{ maxWidth: 720 }}>Street View shows an underpass at Chandeswar. The map had missed it, and the earlier plan ignored it. These four village groups already have a short way across, so they leave the plan.</p>
      <canvas ref={canvas} width={720} height={360} role="img" aria-label="Aerial drawing of Chandeswar, where an underpass is already there." style={{ display: "block", width: "min(100%, 720px)", height: "auto", background: "#1F5C3F", margin: "18px 0" }} />
      <ul>
        {groups.map((row) => (
          <li key={row.place}>{row.villages_served.replaceAll("; ", ", ")}: {api.num(row.people)} people, underpass at km {row.km_along_stretch.toFixed(1)}.</li>
        ))}
      </ul>
    </section>
  );
}

function Decide({ data }: { data: SiteData }) {
  const api = sceneApi();
  const [k, setK] = useState(Math.min(data.slider_default ?? 6, data.slider_max));
  const [showDemand, setShowDemand] = useState(false);
  const [demandL, setDemandL] = useState<"L0p5" | "L1" | "L2">("L1");
  const [found, setFound] = useState<Array<{ km: number; m: number[] }>>([]);
  const canvas = useRef<HTMLCanvasElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const scroller = useRef<HTMLDivElement>(null);
  const [W, setW] = useState(1100);
  const served = api.CUT.map((row, i) => (data.cut[i]?.already_served ? i : -1)).filter((i) => i >= 0);
  const checked = safeSkip(api.CUT, readChecks());
  const skip = [...new Set([...served, ...found.flatMap((f) => f.m), ...checked])];
  const sites = api.plan(k, skip);
  const ok = sites.flatMap((s: { m: number[] }) => s.m);
  const total = api.sum(ok);
  const left = api.CUT.length - skip.length - ok.length;
  const row = data.compare.find((r) => r.k === k);

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setW(Math.max(1100, Math.round(el.clientWidth))));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  useEffect(() => {
    if (!canvas.current) return;
    return api.strip(canvas.current, W, 470, sites, skip, served);
  }, [k, W, found, data, skip.join(","), served.join(",")]);

  useEffect(() => {
    const el = scroller.current;
    if (!el || sites.length === 0) return;
    const first = Math.min(...sites.map((s: { km: number }) => s.km));
    const x = W * 0.025 + (first / data.length_km) * W * 0.95;
    el.scrollLeft = Math.max(0, x - el.clientWidth / 2);
  }, [sites.map((s: { km: number }) => s.km).join(","), W, data.length_km]);

  const list = (m: number[]) => {
    const n = [...m].sort((a, b) => api.CUT[b][1] - api.CUT[a][1]).map((i) => api.CUT[i][0]);
    return n.length < 2 ? n[0] : n.slice(0, -1).join(", ") + " and " + n[n.length - 1];
  };

  return (
    <div>
      <section style={{ background: "#16201B", color: "#FFFFFF" }}>
        <header style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "4px 28px", padding: "18px clamp(18px, 3.6vw, 52px)" }}>
          <a href="#see" style={{ color: "#FFD02E", fontWeight: 800, fontSize: 22, textDecoration: "none", minHeight: 44, display: "flex", alignItems: "center" }}>Cut in Half</a>
          <Nav current="decide" />
        </header>
        <div style={{ padding: "26px clamp(18px, 3.6vw, 52px) 44px", display: "flex", flexWrap: "wrap", alignItems: "end", gap: "10px 48px" }}>
          <h1 aria-live="polite" style={{ margin: 0, flex: "999 1 640px", fontWeight: 800, letterSpacing: "-.035em" }}>
            <span style={{ display: "block", color: "#FFD02E", fontSize: "clamp(92px, 18vw, 272px)", lineHeight: 0.8, letterSpacing: "-.03em", fontVariantNumeric: "tabular-nums" }}>{api.num(total)}</span>
            <span style={{ display: "block", marginTop: 26, fontSize: "clamp(28px, 3.3vw, 48px)", lineHeight: 1.02, letterSpacing: "-.035em" }}>people would get a short way to high school.</span>
          </h1>
          <div style={{ flex: "1 1 330px" }}>
            <label htmlFor="k" style={{ fontWeight: 800, fontSize: 30, letterSpacing: "-.03em" }}>{k === 1 ? "1 new crossing" : `${k} new crossings`}</label>
            <input id="k" type="range" min={0} max={data.slider_max} step={1} value={k} onChange={(e) => setK(+e.target.value)} />
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 17 }}>
              <span>Build none</span>
              <span>{data.k_reaches_everyone} reaches everyone</span>
            </div>
          </div>
        </div>
      </section>
      <div ref={scroller} style={{ overflowX: "auto", background: "#1F5C3F" }}>
        <div ref={box} style={{ minWidth: 1100, height: 470 }}>
          <canvas ref={canvas} role="img" aria-label={`The highway drawn straight, with ${sites.length} new crossings.`} style={{ display: "block", width: "100%", height: "100%" }} />
        </div>
      </div>
      <p className="scroll-hint">The straight road scrolls sideways.</p>
      {data.demand && (
        <section style={{ padding: "22px clamp(18px, 3.6vw, 52px)", background: "#F4F1E6" }}>
          <label style={{ display: "flex", gap: 10, alignItems: "center", fontWeight: 800 }}>
            <input type="checkbox" checked={showDemand} onChange={(e) => setShowDemand(e.target.checked)} />
            Show where people need to cross
          </label>
          {showDemand && (
            <>
              <p>{data.demand.note}</p>
              <div style={{ display: "flex", gap: 12, marginBottom: 12 }}>
                {([["L0p5", "What if 0.5 km"], ["L1", "What if 1 km"], ["L2", "What if 2 km"]] as const).map(([key, label]) => (
                  <button key={key} onClick={() => setDemandL(key)} style={{ minHeight: 40, padding: "0 14px", font: "inherit", fontWeight: 700, background: demandL === key ? "#FFD02E" : "#FFFFFF", border: "1px solid #16201B" }}>{label}</button>
                ))}
              </div>
              <DemandBand values={data.demand[demandL]} />
              <p>Estimated from where people live and where places are. Not a count.</p>
            </>
          )}
        </section>
      )}
      <div style={{ padding: "18px clamp(18px, 3.6vw, 52px)", background: "#FFD02E", fontWeight: 600 }}>
        All {data.length_km.toFixed(1)} km, pulled straight. No safe way across found yet: {left}. Already has an underpass: {served.length}. {data.km_note}
      </div>
      {found.length === 0 && k > 0 && row && (
        <section style={{ padding: "88px clamp(18px, 3.6vw, 52px) 30px" }}>
          <h2 style={{ margin: "0 0 40px", fontWeight: 800, fontSize: "clamp(46px, 6.4vw, 92px)", lineHeight: 0.9, letterSpacing: "-.035em" }}>Same number of crossings.<br />Far more people.</h2>
          {[
            ["Our plan", total, "#FFD02E"],
            ["One at each of the biggest cut-off villages", row.biggest_village_people, "#B4C3B8"],
            ["Evenly spaced, average of 400 starts", row.even_spacing_people, "#B4C3B8"],
          ].map((r) => (
            <div key={String(r[0])} style={{ position: "relative", display: "flex", justifyContent: "space-between", alignItems: "center", minHeight: 92, padding: "12px 24px", background: "#E6EAE6", marginBottom: 14 }}>
              <div style={{ position: "absolute", left: 0, top: 0, bottom: 0, width: `${(Number(r[1]) / (data.still_need_people || data.headline_people)) * 100}%`, background: String(r[2]) }} />
              <span style={{ position: "relative", fontWeight: 600, fontSize: 22 }}>{r[0]}</span>
              <span style={{ position: "relative", fontWeight: 800, fontSize: 50, letterSpacing: "-.035em" }}>{api.num(Number(r[1]))}</span>
            </div>
          ))}
          <p>People with a short way across, out of the {api.num(data.still_need_people || data.headline_people)} who still need a crossing. The nearest high school is across the highway for all {data.headline_villages} villages. Short means at most {data.short_m} m longer than walking straight there.</p>
          {row.even_spacing_low != null && row.even_spacing_high != null && (
            <p>Even spacing is the average of 400 starting points. The lowest start reaches {api.num(row.even_spacing_low)} people and the highest reaches {api.num(row.even_spacing_high)}.</p>
          )}
        </section>
      )}
      <section style={{ padding: "70px clamp(18px, 3.6vw, 52px) 84px" }}>
        <h2 style={{ margin: "0 0 12px", fontWeight: 800, fontSize: "clamp(46px, 6.4vw, 92px)", lineHeight: 0.9, letterSpacing: "-.035em" }}>Where they go.</h2>
        <p style={{ maxWidth: 680 }}>Found a safe crossing already there? Say so, and the plan moves on to other villages. {data.km_note}</p>
        {served.length > 0 && (
          <p style={{ fontWeight: 600, background: "#E6EAE6", padding: "12px 16px" }}>Already has an underpass: {served.map((i) => api.CUT[i][0]).join(", ")}.</p>
        )}
        {checked.length > 0 && (
          <p style={{ fontWeight: 600 }}>Checked safe: {checked.map((i) => api.CUT[i][0]).join(", ")}. {checked.length === 1 ? "That village leaves the plan." : "Those villages leave the plan."}</p>
        )}
        {found.length > 0 && (
          <div style={{ display: "flex", justifyContent: "space-between", padding: "14px 20px", background: "#FFD02E", fontWeight: 600 }}>
            <span>Already there: km {found.map((f) => f.km.toFixed(1)).join(", km ")}. Plan updated.</span>
            <button onClick={() => setFound(found.slice(0, -1))} style={{ minHeight: 46, padding: "0 22px", font: "inherit", fontWeight: 800, color: "#FFFFFF", background: "#16201B", border: 0 }}>Undo</button>
          </div>
        )}
        {sites.length === 0 && <p style={{ fontWeight: 600, fontSize: 24 }}>Move the slider to add crossings.</p>}
        <ol style={{ listStyle: "none", margin: 0, padding: 0 }}>
          {sites.map((s: { km: number; m: number[] }) => (
            <li key={s.km} style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 12, minHeight: 104, borderTop: "4px solid #16201B" }}>
              <strong style={{ flex: "0 0 88px", fontWeight: 800, fontSize: 36, letterSpacing: "-.05em" }}>{s.km.toFixed(1)}</strong>
              <span style={{ flex: "1 1 180px", minWidth: 0 }}><strong>{api.num(api.sum(s.m))} people</strong><br />{list(s.m)}</span>
              <button onClick={() => setFound([...found, { km: s.km, m: s.m }])} style={{ minHeight: 46, padding: "0 16px", font: "inherit", fontWeight: 600, background: "#FFFFFF", border: "2.5px solid #16201B" }}>Already there</button>
              <a href="#check" style={{ minHeight: 46, display: "flex", alignItems: "center" }}>Check</a>
            </li>
          ))}
        </ol>
      </section>
      <section style={{ padding: "64px clamp(18px, 3.6vw, 52px)", background: "#1F5C3F", color: "#FFFFFF" }}>
        <h2 style={{ margin: "0 0 30px", fontWeight: 800, fontSize: "clamp(38px, 4.6vw, 66px)", lineHeight: 0.92, letterSpacing: "-.035em" }}>What this can’t tell you.</h2>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(270px, 100%), 1fr))", gap: "26px 40px", fontSize: 20 }}>
          <p>How many people walk to high school. We only know how many live there.</p>
          <p>What to build. An engineer picks an underpass, a bridge or a protected crossing after a visit.</p>
          <p>Whether a safe crossing already exists. Four underpasses were seen on Street View. A person has not confirmed them on the ground.</p>
          <p>What happens after a crossing is built. That needs a visit.</p>
        </div>
      </section>
      <Footer data={data} />
    </div>
  );
}

function Check({ data, sel, setSel }: { data: SiteData; sel: number; setSel: (n: number) => void }) {
  const api = sceneApi();
  const canvas = useRef<HTMLCanvasElement>(null);
  const sceneBox = useRef<HTMLDivElement>(null);
  const [sceneSize, setSceneSize] = useState({ w: 390, h: 336 });
  const [step, setStep] = useState<"ask" | "kind" | "done">("ask");
  const [answer, setAnswer] = useState("");
  const [kind, setKind] = useState("");
  const c = api.CUT[sel];
  const saved = useMemo(() => readChecks(), [answer, step, sel]);

  useEffect(() => {
    const row = readChecks()[c[0]] as SavedCheck | undefined;
    if (row) {
      setAnswer(row.answer);
      setKind(row.kind || row.answer);
      setStep("done");
    } else {
      setAnswer("");
      setKind("");
      setStep("ask");
    }
  }, [sel, c]);

  useEffect(() => {
    const el = sceneBox.current;
    if (!el) return;
    const ro = new ResizeObserver(() => {
      const w = Math.round(el.clientWidth);
      const h = Math.round(el.clientHeight);
      if (w && h) setSceneSize({ w, h });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  useEffect(() => {
    if (!canvas.current) return;
    const V = api.view(sel, sceneSize.w, sceneSize.h, { cx: 0.52, mid: 0.47, fitW: 0.5, up: 0.2, down: 0.32, tilt: -5 });
    const f = Math.max(0.55, Math.min(1.05, sceneSize.w / 520));
    return api.scene(canvas.current, V, { f, crossing: V.k });
  }, [sel, sceneSize]);

  const finish = (value: string, label = value) => {
    const next = { ...readChecks(), [c[0]]: { village: c[0], answer: value, kind: label, saved_at: new Date().toISOString() } };
    localStorage.setItem(STORE, JSON.stringify(next));
    setAnswer(value);
    setKind(label);
    setStep("done");
  };

  const download = () => {
    const rows = Object.values(JSON.parse(localStorage.getItem(STORE) || "{}")) as Array<{ village: string; answer: string }>;
    const blob = new Blob([reviewCsv(rows)], { type: "text/csv" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "reviewed.csv";
    a.click();
  };

  let title = "";
  let body = "";
  if (answer === "safe") {
    const served = data.cut.map((row, i) => (row.already_served ? i : -1)).filter((i) => i >= 0);
    const site = villagesForSite(api.CUT, sel);
    const planLeft = (k: number, extra: number[]) => api.plan(k, [...new Set([...served, ...extra])]);
    const freed = freedVillages(planLeft, site, data.slider_default ?? 6);
    const names = site.map((i) => api.CUT[i][0]);
    const siteText = names.length < 2 ? names[0] : names.slice(0, -1).join(", ") + " and " + names[names.length - 1];
    title = "Good. The plan can move on.";
    if (freed.length) {
      const freedNames = freed.map((i) => api.CUT[i][0]);
      const freedText = freedNames.length < 2 ? freedNames[0] : freedNames.slice(0, -1).join(", ") + " and " + freedNames[freedNames.length - 1];
      body = `${kind || "Safe crossing"} saved. ${siteText} leave the plan. With 6 crossings, the freed crossing now reaches ${freedText}, ${api.num(api.sum(freed))} people.`;
    } else {
      body = `${kind || "Safe crossing"} saved. ${siteText} leave the plan. With 6 crossings, no other village is newly reached.`;
    }
  }
  if (answer === "gap") { title = "That’s not safe enough."; body = "A gap in the median is not treated as a safe crossing. This site stays on the list."; }
  if (answer === "no") { title = "Then it stays on the list."; body = `${api.num(c[1])} people live in ${c[0]}.`; }
  if (answer === "unsure") { title = "Someone will look again."; body = "The site stays on the list, marked not checked."; }

  return (
    <div style={{ minHeight: "100vh", background: "#FFD02E" }}>
      <header style={{ display: "flex", justifyContent: "space-between", padding: 16, background: "#16201B" }}>
        <a href="#decide" style={{ color: "#FFD02E", fontWeight: 800, textDecoration: "none" }}>All sites</a>
        <Nav current="check" />
      </header>
      <section style={{ padding: "18px 20px", background: "#F4F1E6" }}>
        <h2 style={{ margin: "0 0 10px", fontWeight: 800, letterSpacing: "-.035em" }}>Underpasses seen on Street View</h2>
        {(data.underpasses || []).map((row) => (
          <p key={row.place} style={{ margin: "0 0 12px" }}>
            <strong>{row.place}</strong>, km {row.km_along_stretch.toFixed(1)}. {row.what_is_there}. Photo date {row.photo_date}.{" "}
            <a href={row.street_view_link} target="_blank" rel="noreferrer">Street View</a>.{" "}
            {row.confirmed_by_person ? `Confirmed by ${row.confirmed_by_person}.` : "Seen on Street View, not yet confirmed by a person."}
          </p>
        ))}
        <h2 style={{ margin: "16px 0 10px", fontWeight: 800, letterSpacing: "-.035em" }}>Sites still open</h2>
        {(data.open_site_notes || []).map((row) => (
          <p key={row.km} style={{ margin: "0 0 10px" }}><strong>km {row.km.toFixed(1)}</strong> ({row.villages}): {row.note}</p>
        ))}
      </section>
      <label style={{ display: "block", padding: "12px 20px", fontWeight: 600 }}>
        Village
        <select value={sel} onChange={(e) => { setSel(+e.target.value); setStep("ask"); setAnswer(""); }} style={{ display: "block", marginTop: 6, minHeight: 44, font: "inherit", width: "100%" }}>
          {api.CUT.map((row, i) => <option key={row[0] + i} value={i}>{row[0]}</option>)}
        </select>
      </label>
      <div className="check-layout">
      <div ref={sceneBox} className="check-scene">
        <canvas ref={canvas} role="img" aria-label={`Aerial drawing of ${c[0]} and ${c[6]}`} style={{ display: "block", width: "100%", height: "100%" }} />
      </div>
      <main className="check-ask">
        {step === "ask" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 11 }}>
            <h1 style={{ margin: 0, fontWeight: 800, fontSize: 45, lineHeight: 0.9, letterSpacing: "-.035em" }}>Is there a safe way across here?</h1>
            <button onClick={() => setStep("kind")} style={btn("#16201B", "#fff")}>Yes</button>
            <button onClick={() => finish("no")} style={btn("#fff", "#16201B")}>No, nothing</button>
            <button onClick={() => finish("unsure")} style={btn("#fff", "#16201B")}>Can’t tell</button>
            <p style={{ fontWeight: 600 }}>Stand well away from the traffic. Don’t cross to check.</p>
          </div>
        )}
        {step === "kind" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <h1 style={{ margin: 0, fontWeight: 800, fontSize: 45, letterSpacing: "-.035em" }}>What is it?</h1>
            {[["Underpass", "safe"], ["Footbridge", "safe"], ["Crossing with signals", "safe"], ["Just a gap in the median", "gap"]].map(([label, value]) => (
              <button key={label} onClick={() => finish(value, label)} style={btn("#fff", "#16201B")}>{label}</button>
            ))}
            <button onClick={() => setStep("ask")} style={{ alignSelf: "flex-start", background: "none", border: 0, textDecoration: "underline", font: "inherit" }}>Back</button>
          </div>
        )}
        {step === "done" && (
          <div>
            <h1 style={{ fontWeight: 800, fontSize: 45, lineHeight: 0.9, letterSpacing: "-.035em" }}>{title}</h1>
            <p>{body}</p>
            <p>Saved answer: {kind || answer}. Saved in this browser only. Nothing is sent anywhere.</p>
            <button onClick={download} style={btn("#16201B", "#fff")}>Download answers as CSV</button>
            <button onClick={() => { setStep("ask"); setAnswer(""); setKind(""); }} style={{ display: "block", marginTop: 12, background: "none", border: 0, textDecoration: "underline", font: "inherit" }}>Change my answer</button>
          </div>
        )}
      </main>
      </div>
      <Footer data={data} />
    </div>
  );
}

function btn(bg: string, color: string): { minHeight: number; padding: string; textAlign: "left"; font: string; fontWeight: number; fontSize: number; letterSpacing: string; color: string; background: string; border: number; cursor: string } {
  return { minHeight: 66, padding: "0 20px", textAlign: "left", font: "inherit", fontWeight: 800, fontSize: 22, letterSpacing: "-.02em", color, background: bg, border: 0, cursor: "pointer" };
}

function DemandBand({ values }: { values: number[] }) {
  const peak = Math.max(...values, 1);
  return (
    <div aria-label="Crossing demand along the road" style={{ display: "flex", alignItems: "end", gap: 1, height: 90, background: "#1F5C3F", padding: "8px 4px" }}>
      {values.filter((_, i) => i % 4 === 0).map((v, i) => (
        <div key={i} style={{ flex: 1, height: `${Math.max(2, (v / peak) * 100)}%`, background: "#FFD02E" }} />
      ))}
    </div>
  );
}

const STRESS_WORDS: Record<string, string> = {
  remove_20pct_high_schools: "One in five high schools left out",
  remove_20pct_possible_crossings: "Mapped crossing points left out",
  short_300m: "Short means 300 m",
  short_500m: "Short means 500 m",
  short_800m: "Short means 800 m",
  limit_2000m: "High school within 2 km",
  limit_3000m: "High school within 3 km",
  limit_5000m: "High school within 5 km",
  with_side_uncertain: "Villages whose side is uncertain included",
  move_settlements_100m: "Villages moved 100 m",
  bend_1_1: "Walk 1.1 times as long",
  "bend_1.1": "Walk 1.1 times as long",
  "bend_1.2": "Walk 1.2 times as long",
  "bend_1.3": "Walk 1.3 times as long",
  "bend_1.4": "Walk 1.4 times as long",
  "bend_1.5": "Walk 1.5 times as long",
  "bend_1.6": "Walk 1.6 times as long",
};

function BlockScores({ blocks }: { blocks: Array<{ model: string; block: number; logpd_sum: number }> }) {
  const rows = blocks.filter((row) => row.model === "M2" || row.model === "M4");
  const ids = [...new Set(rows.map((row) => row.block))].sort((a, b) => a - b);
  const vals = rows.map((row) => row.logpd_sum);
  const lo = Math.min(...vals);
  const hi = Math.max(...vals);
  const width = (value: number) => `${Math.max(2, ((value - lo) / (hi - lo || 1)) * 100)}%`;
  return (
    <div style={{ marginTop: 22 }}>
      <p>Each pair is one hidden 10 km block. A longer bar means that model predicted that hidden block better.</p>
      <p style={{ fontWeight: 600 }}>Green: people and activity. Yellow: crossing demand.</p>
      {ids.map((block) => {
        const plain = rows.find((row) => row.block === block && row.model === "M2");
        const demand = rows.find((row) => row.block === block && row.model === "M4");
        return (
          <div key={block} style={{ display: "grid", gridTemplateColumns: "72px 1fr", gap: 8, alignItems: "center", marginBottom: 8 }}>
            <span>Block {block + 1}</span>
            <div>
              <div style={{ background: "#E6EAE6", height: 10, marginBottom: 3 }}>
                <div style={{ width: plain ? width(plain.logpd_sum) : "0%", height: "100%", background: "#1F5C3F" }} />
              </div>
              <div style={{ background: "#E6EAE6", height: 10 }}>
                <div style={{ width: demand ? width(demand.logpd_sum) : "0%", height: "100%", background: "#FFD02E" }} />
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}

function Sure({ data }: { data: SiteData }) {
  const api = sceneApi();
  const main = data.crash?.results?.find((r) => r.label === "pedestrian_500m");
  const scores = data.demand_model ? Object.entries(data.demand_model.scores) : [];
  const worst = scores.length ? Math.min(...scores.map(([, row]) => row.logpd_sum)) : -1;
  const best = scores.length ? Math.max(...scores.map(([, row]) => row.logpd_sum)) : 0;
  return (
    <div>
      <header style={{ display: "flex", justifyContent: "space-between", padding: "18px clamp(18px, 3.6vw, 52px)", background: "#16201B" }}>
        <a href="#see" style={{ color: "#FFD02E", fontWeight: 800, textDecoration: "none" }}>Cut in Half</a>
        <Nav current="sure" />
      </header>
      <main style={{ padding: "48px clamp(18px, 3.6vw, 52px)", maxWidth: 900 }}>
        <h1 style={{ fontWeight: 800, fontSize: "clamp(46px, 7vw, 84px)", lineHeight: 0.9, letterSpacing: "-.035em" }}>How sure are we?</h1>
        <p>We know that {data.headline_villages} villages, home to {api.num(data.headline_people)} people, have their nearest high school across this highway. We know who lives there, not who walks.</p>
        <p>We tested the plan by changing the data, and we hid parts of NH-2 to see whether crossing demand predicted crashes better than population and activity.</p>
        <p>We could not show that crossing demand predicts crashes better. The earlier crash test was not supported. Street View shows four underpasses, and a person has not yet checked them on the ground.</p>
        {data.demand_model && (
          <>
            <h2 style={{ letterSpacing: "-.035em" }}>Hidden-block scores</h2>
            <p>A less negative score means the model predicted the hidden crashes better. The average-only model scored best.</p>
            {scores.map(([name, row]) => (
              <div key={name} style={{ display: "grid", gridTemplateColumns: "minmax(110px, 180px) 1fr 70px", gap: 8, alignItems: "center", marginBottom: 8 }}>
                <span>{({ M0: "Average only", M1: "People nearby", M2: "People and activity", M3: "Nearest place across", M4: "Crossing demand" } as Record<string, string>)[name] || name}</span>
                <div style={{ background: "#E6EAE6", height: 18 }}>
                  <div style={{ width: `${Math.max(2, ((row.logpd_sum - worst) / (best - worst || 1)) * 100)}%`, height: "100%", background: name === "M4" ? "#FFD02E" : "#1F5C3F" }} />
                </div>
                <span>{row.logpd_sum.toFixed(0)}</span>
              </div>
            ))}
            {data.demand_model.blocks && <BlockScores blocks={data.demand_model.blocks} />}
          </>
        )}
        {data.stress && (
          <>
            <h2 style={{ letterSpacing: "-.035em" }}>What our 10 sites still reach</h2>
            <p>The bars keep our 10 sites fixed and change the data. They show the middle share of people those sites still reach, compared with the best 10 for the changed data. The range is the 10% to 90% share.</p>
            {data.stress.filter((row) => row.reach_share_median != null).map((row) => (
              <div key={row.test} style={{ marginBottom: 10 }}>
                <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                  <span>{STRESS_WORDS[row.test] || row.test}</span>
                  <span>{Math.round((row.reach_share_median || 0) * 100)}% · {Math.round((row.reach_share_p10 || 0) * 100)}% to {Math.round((row.reach_share_p90 || 0) * 100)}%</span>
                </div>
                <div style={{ background: "#E6EAE6", height: 14, position: "relative" }}>
                  <div style={{ position: "absolute", left: `${Math.round((row.reach_share_p10 || 0) * 100)}%`, width: `${Math.max(1, Math.round(((row.reach_share_p90 || 0) - (row.reach_share_p10 || 0)) * 100))}%`, height: "100%", background: "#B4C3B8" }} />
                  <div style={{ position: "absolute", left: 0, width: `${Math.round((row.reach_share_median || 0) * 100)}%`, height: 6, top: 4, background: "#1F5C3F" }} />
                </div>
              </div>
            ))}
          </>
        )}
        <details>
          <summary style={{ fontWeight: 800, cursor: "pointer" }}>Details</summary>
          <p>{data.label_not_checked} No satellite error rate is available until a person returns the review file.</p>
          <h2>Crash test</h2>
          {!data.crash && <p>The crash test is not finished. No claim is made from our own crash data.</p>}
          {data.crash && main && (
            <p>
              Result: {data.crash.reading}.
              {main.with_measure.rate_ratio != null && ` Rate ratio ${main.with_measure.rate_ratio.toFixed(2)} (${main.with_measure.ci_low?.toFixed(2)} to ${main.with_measure.ci_high?.toFixed(2)}).`}
              {main.circular_shift.p != null && ` Circular-shift p ${main.circular_shift.p.toFixed(3)}.`}
              {" "}This is one highway outside Odisha. It does not show that a crossing prevents crashes.
            </p>
          )}
          <h2>Crossing demand on hidden parts of NH-2</h2>
          {!data.demand_model && <p>The demand model is not finished.</p>}
          {data.demand_model && (
            <>
              <p>{data.demand_model.decision}</p>
              <p>
                On hidden 10 km blocks, demand minus population and activity scored {data.demand_model.m4_minus_m2.mean_diff.toFixed(2)},
                with a 90% range from {data.demand_model.m4_minus_m2.p05.toFixed(2)} to {data.demand_model.m4_minus_m2.p95.toFixed(2)}.
              </p>
              <ul>
                {Object.entries(data.demand_model.scores).map(([name, row]) => (
                  <li key={name}>{({ M0: "Average only", M1: "People nearby", M2: "People and activity", M3: "Nearest place across", M4: "Crossing demand" } as Record<string, string>)[name] || name}: hidden score {row.logpd_sum.toFixed(1)}. Share of hidden crashes in the top 20% of road length: {Math.round(row.top20_crash_share * 100)}%.</li>
                ))}
              </ul>
              {data.demand_model.effect_m4.mean != null && (
                <p>On the whole road, the demand effect was {data.demand_model.effect_m4.mean.toFixed(2)} ({data.demand_model.effect_m4.p05?.toFixed(2)} to {data.demand_model.effect_m4.p95?.toFixed(2)}). That fit is not the hidden-block test.</p>
              )}
              <p>
                Contrast test, crashes with no pedestrian: demand minus population and activity scored {data.demand_model.contrast.mean_diff.toFixed(2)},
                range {data.demand_model.contrast.p05.toFixed(2)} to {data.demand_model.contrast.p95.toFixed(2)}.
              </p>
              {data.demand_model.circular_shift_p != null && <p>Circular-shift p {data.demand_model.circular_shift_p.toFixed(3)}.</p>}
              {data.demand_model.m5_skipped && <p>The smooth pattern along the road was too slow to fit, so that model is not reported.</p>}
              <p>This comparison uses NH-2. It is not a crash prediction for NH-16.</p>
            </>
          )}
          <h2>Stress tests</h2>
          {!data.stress && <p>Stress tests are not finished.</p>}
          {data.stress && (
            <ul>
              {data.stress.map((row) => (
                <li key={row.test}>
                  {STRESS_WORDS[row.test] || row.test}: the top 10 stayed the same in {Math.round(row.share_runs_same_top10 * 100)}% of checks. {row.steady ? "Steady." : "Not steady."}
                  {row.reach_share_median != null && ` Our fixed 10 sites still reached a middle share of ${Math.round(row.reach_share_median * 100)}%, with a 10% to 90% range from ${Math.round((row.reach_share_p10 || 0) * 100)}% to ${Math.round((row.reach_share_p90 || 0) * 100)}%.`}
                </li>
              ))}
            </ul>
          )}
          <h2>Limits</h2>
          <p>We know who lives near the highway, not who walks. Counts are residents, not trips by children.</p>
          <p>OpenStreetMap crossings are mostly unmapped. The plan assumes no safe crossing until a person checks.</p>
          <p>On all of NH-16 in Odisha, {data.odisha.headline_villages} of {data.odisha.with_high_school_3km} villages with a high school within 3 km have that nearest high school across the highway, home to {api.num(data.odisha.headline_people)} people. Those {data.odisha.headline_villages} villages have not been checked for underpasses.</p>
        </details>
      </main>
      <Footer data={data} />
    </div>
  );
}

function Sheet({ data, sel }: { data: SiteData; sel: number }) {
  const api = sceneApi();
  const c = api.CUT[sel];
  const site = data.sites?.find((row) => row.villages.split("; ").includes(c[0])) || null;
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    const center: [number, number] = site ? [site.lon, site.lat] : [c[14], c[15]];
    try {
      const map = new maplibregl.Map({
        container: ref.current,
        style: {
          version: 8,
          sources: { osm: { type: "raster", tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"], tileSize: 256, attribution: "© OpenStreetMap contributors" } },
          layers: [{ id: "osm", type: "raster", source: "osm" }],
        },
        center,
        zoom: 14,
      });
      new maplibregl.Marker().setLngLat(center).addTo(map);
      return () => map.remove();
    } catch {
      return;
    }
  }, [sel, site?.lon, site?.lat]);
  const checks = [
    "Is a safe crossing already here?",
    "Which side is the village on?",
    "Which side is the high school on?",
    "Can people wait off the carriageway?",
    "Is the sight line clear?",
    "What should be built: underpass, bridge, or a protected crossing?",
  ];
  return (
    <div style={{ padding: 32, maxWidth: 800 }}>
      <p className="noprint"><a href="#see">Back</a> · <button onClick={() => window.print()}>Print this sheet</button></p>
      <h1>{c[0]}</h1>
      <p>{api.num(c[1])} people. Nearest high school: {c[6]}, {api.far(c[9])}.</p>
      <p>Same side: {c[10] == null ? "not mapped" : api.far(c[10])}.</p>
      {site && <p>Planned crossing: {site.lat.toFixed(5)}, {site.lon.toFixed(5)}. It serves {site.villages.replaceAll("; ", ", ")}, {api.num(site.people)} people.</p>}
      <div ref={ref} className="mapbox" style={{ height: 220, margin: "12px 0" }} />
      <p>{data.km_note}</p>
      <p>Not known: whether a safe crossing already exists. {data.label_not_checked}</p>
      <p>What to build is for the engineer after a visit. See IRC:103.</p>
      <ul style={{ listStyle: "none", padding: 0 }}>
        {checks.map((item) => (
          <li key={item} style={{ margin: "8px 0" }}>☐ {item}</li>
        ))}
      </ul>
      <p>Engineer signature ______________________ Date __________</p>
      <p>{data.credits}</p>
    </div>
  );
}

function MapView({ data, sel }: { data: SiteData; sel: number }) {
  const api = sceneApi();
  const c = api.CUT[sel];
  const ref = useRef<HTMLDivElement>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (!ref.current) return;
    try {
      const map = new maplibregl.Map({
        container: ref.current,
        style: {
          version: 8,
          sources: { osm: { type: "raster", tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"], tileSize: 256, attribution: "© OpenStreetMap contributors" } },
          layers: [{ id: "osm", type: "raster", source: "osm" }],
        },
        center: [c[14], c[15]],
        zoom: 14,
      });
      new maplibregl.Marker().setLngLat([c[14], c[15]]).addTo(map);
      map.on("error", () => setFailed(true));
      return () => map.remove();
    } catch {
      setFailed(true);
    }
  }, [sel]);
  return (
    <div>
      <header style={{ padding: 16 }}><a href="#see">Back to See</a></header>
      <h1 style={{ padding: "0 16px" }}>{c[0]} on a north-up map</h1>
      <p style={{ padding: "0 16px" }}>The drawing uses the same village position. Map tiles can fail; the rest of the site still works.</p>
      {failed && <p style={{ padding: "0 16px" }}>Map tiles did not load.</p>}
      <div ref={ref} className="mapbox" />
      <Footer data={data} />
    </div>
  );
}
