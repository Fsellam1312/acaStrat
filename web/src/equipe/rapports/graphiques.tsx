// Graphiques en SVG (aucune dépendance, fonctionnent hors ligne).
// Règles : une seule échelle verticale, traits fins, couleur fixe par entreprise (jamais par rang),
// étiquettes directes quand il y a peu de séries, info-bulle au survol, tableau de données à côté.
import { useState, type ReactNode } from "react";

// Palette catégorielle validée (ordre fixe, sûr pour les daltonismes en séries adjacentes).
// Palette catégorielle validée sur la surface sombre #0e1424 (contraste, daltonismes, écart entre voisines).
export const COULEURS = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"];
export const GRIS = "#6c7a9a";
const ENCRE = "#e0e6f2";
const ENCRE_SECONDAIRE = "#8b97b4";
const GRILLE = "#232d45";
const SURFACE = "#0e1424";

/** Couleur d'une entreprise : rang de son identifiant parmi toutes les entreprises (stable d'un graphique à l'autre). */
export function couleurEntreprise(entreprises: string[], f: string) {
  const i = [...entreprises].sort().indexOf(f);
  return i >= 0 ? COULEURS[i % COULEURS.length] : GRIS;
}

function graduations(min: number, max: number, n = 4): number[] {
  if (min === max) { max = min + 1; }
  const brut = (max - min) / n;
  const puissance = Math.pow(10, Math.floor(Math.log10(brut)));
  const pas = [1, 2, 2.5, 5, 10].map((m) => m * puissance).find((p) => p >= brut) ?? brut;
  const debut = Math.floor(min / pas) * pas;
  const t: number[] = [debut];
  while (t[t.length - 1] < max - 1e-9 * Math.abs(max)) t.push(Math.round((t[t.length - 1] + pas) / pas) * pas);
  return t;
}

export type Serie = { id: string; nom: string; couleur: string; valeurs: (number | null)[]; epaisseur?: number };

/** Évolution d'un indicateur au fil des périodes (une seule échelle). */
export function Courbes({ series, periodes, format, hauteur = 240 }: {
  series: Serie[]; periodes: number[]; format: (x: number | null) => string; hauteur?: number;
}) {
  const [survol, setSurvol] = useState<number | null>(null);
  const L = 640, H = hauteur, g = 64, d = series.length <= 4 ? 110 : 16, h = 20, b = 28;
  const toutes = series.flatMap((s) => s.valeurs.filter((v): v is number => v != null));
  if (!toutes.length || periodes.length === 0) return <p className="text-sm text-slate-500">Pas encore de données.</p>;
  const ticks = graduations(Math.min(0, ...toutes), Math.max(...toutes));
  const ymin = ticks[0], ymax = ticks[ticks.length - 1];
  const x = (i: number) => g + (periodes.length === 1 ? (L - g - d) / 2 : (i * (L - g - d)) / (periodes.length - 1));
  const y = (v: number) => h + (H - h - b) * (1 - (v - ymin) / (ymax - ymin || 1));
  const largeurZone = periodes.length > 1 ? (L - g - d) / (periodes.length - 1) : L - g - d;
  return (
    <div className="relative">
      <svg viewBox={`0 0 ${L} ${H}`} className="w-full" role="img">
        {ticks.map((t) => (
          <g key={t}>
            <line x1={g} x2={L - d} y1={y(t)} y2={y(t)} stroke={GRILLE} strokeWidth={1} />
            <text x={g - 8} y={y(t) + 4} textAnchor="end" fontSize={11} fill={ENCRE_SECONDAIRE}>{format(t)}</text>
          </g>
        ))}
        {periodes.map((p, i) => (
          <text key={p} x={x(i)} y={H - 8} textAnchor="middle" fontSize={11} fill={ENCRE_SECONDAIRE}>{`P${p}`}</text>
        ))}
        {survol != null && <line x1={x(survol)} x2={x(survol)} y1={h} y2={H - b} stroke={ENCRE_SECONDAIRE} strokeWidth={1} strokeDasharray="3 3" />}
        {series.map((s) => {
          const pts = s.valeurs.map((v, i) => (v == null ? null : [x(i), y(v)] as const));
          let chemin = "";
          pts.forEach((p, i) => { if (p) chemin += `${chemin && pts[i - 1] ? "L" : "M"}${p[0]},${p[1]}`; });
          const dernier = [...pts].reverse().find((p) => p);
          return (
            <g key={s.id}>
              <path d={chemin} fill="none" stroke={s.couleur} strokeWidth={s.epaisseur ?? 2} strokeLinejoin="round" strokeLinecap="round" />
              {pts.map((p, i) => p && (
                <circle key={i} cx={p[0]} cy={p[1]} r={survol === i ? 4.5 : 3} fill={s.couleur} stroke={SURFACE} strokeWidth={1.5} />
              ))}
              {series.length <= 4 && dernier && (
                <text x={dernier[0] + 8} y={dernier[1] + 4} fontSize={11} fill={ENCRE}>{s.nom}</text>
              )}
            </g>
          );
        })}
        {periodes.map((_, i) => (
          <rect key={i} x={x(i) - largeurZone / 2} y={0} width={largeurZone} height={H} fill="transparent"
            onMouseEnter={() => setSurvol(i)} onMouseLeave={() => setSurvol(null)} />
        ))}
      </svg>
      {survol != null && (
        <div className="pointer-events-none absolute top-2 z-10 rounded-md border border-white/10 bg-surface-haute/95 px-3 py-2 text-xs shadow-xl backdrop-blur"
          style={{ left: `${Math.min(70, (x(survol) / L) * 100 + 2)}%` }}>
          <div className="mb-1 font-semibold">Période {periodes[survol]}</div>
          {series.map((s) => (
            <div key={s.id} className="flex items-center gap-2">
              <span className="inline-block h-2 w-2 rounded-full" style={{ background: s.couleur }} />
              <span className="flex-1">{s.nom}</span>
              <span className="tabular-nums">{format(s.valeurs[survol])}</span>
            </div>
          ))}
        </div>
      )}
      {series.length > 4 && <Legende elements={series.map((s) => [s.nom, s.couleur])} />}
    </div>
  );
}

export function Legende({ elements }: { elements: [string, string][] }) {
  return (
    <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-600">
      {elements.map(([n, c]) => (
        <span key={n} className="inline-flex items-center gap-1.5"><span className="inline-block h-2.5 w-2.5 rounded-full" style={{ background: c }} />{n}</span>
      ))}
    </div>
  );
}

export type Point = { id: string; nom: string; x: number; y: number; couleur: string; type: "marque" | "ideal"; detail?: string };

/** Carte perceptuelle : marques (disques, étiquetés) et points idéaux des segments (cercles creux). */
export function Carte({ points, axeX, axeY }: { points: Point[]; axeX: string; axeY: string }) {
  const T = 460, m = 36;
  const etendue = Math.max(1, ...points.flatMap((p) => [Math.abs(p.x), Math.abs(p.y)])) * 1.15;
  const px = (v: number) => m + ((v + etendue) / (2 * etendue)) * (T - 2 * m);
  const py = (v: number) => T - m - ((v + etendue) / (2 * etendue)) * (T - 2 * m);
  return (
    <svg viewBox={`0 0 ${T} ${T}`} className="mx-auto w-full max-w-[560px]" role="img">
      <rect x={m} y={m} width={T - 2 * m} height={T - 2 * m} fill="#131a2c" stroke={GRILLE} />
      <line x1={px(0)} x2={px(0)} y1={m} y2={T - m} stroke={GRILLE} strokeWidth={1.5} />
      <line x1={m} x2={T - m} y1={py(0)} y2={py(0)} stroke={GRILLE} strokeWidth={1.5} />
      <text x={T - m} y={py(0) - 6} textAnchor="end" fontSize={11} fill={ENCRE_SECONDAIRE}>{axeX} →</text>
      <text x={px(0) + 6} y={m + 12} fontSize={11} fill={ENCRE_SECONDAIRE}>↑ {axeY}</text>
      {points.filter((p) => p.type === "ideal").map((p) => (
        <g key={p.id}>
          <circle cx={px(p.x)} cy={py(p.y)} r={7} fill="none" stroke={ENCRE_SECONDAIRE} strokeWidth={1.5} strokeDasharray="2 2">
            <title>{`${p.nom} (idéal) : ${p.x.toFixed(2)} ; ${p.y.toFixed(2)}`}</title>
          </circle>
          <text x={px(p.x)} y={py(p.y) + 19} textAnchor="middle" fontSize={10} fontStyle="italic" fill={ENCRE_SECONDAIRE}>{p.nom}</text>
        </g>
      ))}
      {points.filter((p) => p.type === "marque").map((p) => (
        <g key={p.id}>
          <circle cx={px(p.x)} cy={py(p.y)} r={5.5} fill={p.couleur} stroke={SURFACE} strokeWidth={2}>
            <title>{`${p.nom}${p.detail ? ` (${p.detail})` : ""} : ${p.x.toFixed(2)} ; ${p.y.toFixed(2)}`}</title>
          </circle>
          <text x={px(p.x) + 8} y={py(p.y) - 6} fontSize={11} fontWeight={600} fill={ENCRE}>{p.nom}</text>
        </g>
      ))}
    </svg>
  );
}

/** Barres horizontales autour de zéro (décomposition, écarts) : bleu = effet positif, rouge = effet négatif. */
export function Barres({ lignes, format }: { lignes: { libelle: ReactNode; valeur: number }[]; format: (x: number) => string }) {
  const max = Math.max(1e-9, ...lignes.map((l) => Math.abs(l.valeur)));
  return (
    <div className="space-y-1.5">
      {lignes.map((l, i) => {
        const largeur = (Math.abs(l.valeur) / max) * 50;
        return (
          <div key={i} className="grid grid-cols-[minmax(8rem,14rem)_1fr_7rem] items-center gap-3 text-sm">
            <span className="text-slate-700">{l.libelle}</span>
            <div className="relative h-4">
              <div className="absolute inset-y-0 left-1/2 w-px bg-slate-300" />
              <div className="absolute inset-y-0.5 rounded-sm" title={format(l.valeur)}
                style={{
                  left: l.valeur >= 0 ? "50%" : `${50 - largeur}%`, width: `${largeur}%`,
                  background: l.valeur >= 0 ? COULEURS[0] : COULEURS[7],
                }} />
            </div>
            <span className={`text-right tabular-nums ${l.valeur < 0 ? "text-red-700" : "text-slate-700"}`}>{format(l.valeur)}</span>
          </div>
        );
      })}
    </div>
  );
}
