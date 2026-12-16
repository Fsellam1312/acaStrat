import { useMemo, useState, type ReactNode } from "react";
import { fmt } from "../../format";
import { libelle } from "../libelles";
import { Carte, couleurEntreprise, GRIS, type Point } from "./graphiques";
import type { Contexte, Etude, Ligne } from "./types";

// Dimensions possibles d'une ligne d'étude, dans l'ordre de préférence pour les lignes du tableau.
const DIMENSIONS = ["entreprise", "marque", "segment", "canal", "categorie", "attribut", "axe", "dimension", "etape", "poste",
  "indicateur", "horizon", "niveau", "periode"];
const ACCESSOIRES = new Set(["n", "erreur_type", "ic"]);

const POURCENTS = new Set(["p", "part", "part_canal", "assistee", "spontanee", "importance"]);
const EUROS = new Set(["budget", "depense", "contribution_attribuee"]);
const ENTIERS = new Set(["sieges", "acheteurs_potentiels", "entites"]);

/** Format d'une valeur d'étude selon sa colonne (et la ligne, pour les colonnes dont l'unité dépend du poste). */
export function formatValeur(ligne: Ligne, cle: string): string {
  const v = ligne[cle];
  if (v == null || typeof v !== "number") return v == null ? "—" : String(v);
  if (cle === "valeur" && ligne.poste) {
    return ["capacite_parc_uc", "projets_acheves"].includes(String(ligne.poste)) ? fmt.entier(v) : fmt.euros(v);
  }
  if (cle === "variation") return String(ligne.indicateur ?? "").includes("contribution") ? fmt.euros(v) : fmt.pourcent(v);
  if (POURCENTS.has(cle)) return fmt.pourcent(v);
  if (EUROS.has(cle)) return fmt.euros(v);
  if (ENTIERS.has(cle)) return fmt.entier(v);
  return fmt.decimal(v);
}

function infobulle(ligne: Ligne, cle: string): string | undefined {
  const ic = (ligne[`${cle}_ic`] ?? (["p", "part"].includes(cle) || Object.keys(ligne).filter((k) => !DIMENSIONS.includes(k) && !ACCESSOIRES.has(k) && !k.endsWith("_ic")).length === 1 ? ligne.ic : undefined)) as unknown;
  const morceaux: string[] = [];
  if (Array.isArray(ic) && ic.length === 2) morceaux.push(`intervalle à 95 % : ${formatValeur({ ...ligne, [cle]: ic[0] }, cle)} à ${formatValeur({ ...ligne, [cle]: ic[1] }, cle)}`);
  if (typeof ligne.erreur_type === "number") morceaux.push(`erreur type : ${fmt.decimal(ligne.erreur_type)}`);
  if (typeof ligne.n === "number") morceaux.push(`n = ${fmt.entier(ligne.n)} répondants`);
  return morceaux.length ? morceaux.join(" · ") : undefined;
}

export function Etudes({ etudes, ctx, vide }: { etudes: Etude[]; ctx: Contexte; vide?: ReactNode }) {
  const [choisie, setChoisie] = useState(0);
  if (!etudes.length) {
    return <p className="text-sm text-slate-500">{vide ?? "Aucune étude livrée pour cette période. Commandez-en dans la section Marché."}</p>;
  }
  const e = etudes[Math.min(choisie, etudes.length - 1)];
  return (
    <div className="grid gap-6 lg:grid-cols-[15rem_minmax(0,1fr)]">
      <ul className="space-y-1">
        {etudes.map((x, i) => (
          <li key={`${x.type}-${x.marche}`}>
            <button onClick={() => setChoisie(i)}
              className={`w-full rounded-md px-3 py-2 text-left text-sm ${i === choisie ? "bg-accent-600 text-white" : "hover:bg-slate-100"}`}>
              <div className="font-medium">{x.nom}</div>
              <div className={`text-xs ${i === choisie ? "text-white/80" : "text-slate-500"}`}>{ctx.nomMarche(x.marche)}{x.renforce ? " · échantillon renforcé" : ""}</div>
            </button>
          </li>
        ))}
      </ul>
      <div className="min-w-0 space-y-6">
        <div>
          <h3 className="text-lg font-semibold">{e.nom} <span className="text-sm font-normal text-slate-500">{ctx.nomMarche(e.marche)}</span></h3>
          {typeof e.n === "number" && <p className="text-xs text-slate-500">Échantillon : {fmt.entier(e.n)} personnes interrogées. Survolez une valeur pour voir sa marge d'erreur.</p>}
        </div>
        {e.sans_objet ? <p className="text-sm text-slate-500">Étude sans objet pour cette période (pas de données sur ce marché).</p> : (
          <>
            {e.type === "E6" && <CartePerceptuelle key={`${e.marche}-${e.periode}`} etude={e} ctx={ctx} />}
            {Object.entries(e.tableaux).map(([nom, lignes]) => (
              <TableauEtude key={`${e.type}-${e.marche}-${e.periode}-${nom}`} nom={nom} lignes={lignes} ctx={ctx} />
            ))}
          </>
        )}
      </div>
    </div>
  );
}

function libelleModalite(dim: string, v: unknown, ctx: Contexte): string {
  if (v == null) return "—";
  if (dim === "marque") return ctx.nomMarque(String(v));
  if (dim === "entreprise") return ctx.nomEntreprise(String(v));
  if (dim === "attribut" || dim === "dimension") return ctx.nomAttribut(String(v));
  if (dim === "periode") return `P${v}`;
  return libelle(String(v));
}

function TableauEtude({ nom, lignes, ctx }: { nom: string; lignes: Ligne[]; ctx: Contexte }) {
  const premiere = lignes[0] ?? {};
  let dims = Object.keys(premiere).filter((k) => DIMENSIONS.includes(k));
  if (dims.includes("marque") && dims.includes("entreprise")) dims = dims.filter((k) => k !== "entreprise");
  const valeurs = Object.keys(premiere).filter((k) => !DIMENSIONS.includes(k) && !ACCESSOIRES.has(k) && !k.endsWith("_ic"));
  const [valeur, setValeur] = useState(valeurs[0]);
  const filtreDim = dims.length >= 3 ? (dims.includes("segment") ? "segment" : dims[0]) : null;
  const modalitesFiltre = useMemo(() => (filtreDim ? [...new Set(lignes.map((l) => l[filtreDim]))] : []), [lignes, filtreDim]);
  const [filtre, setFiltre] = useState<unknown>(modalitesFiltre[0]);
  const reste = dims.filter((k) => k !== filtreDim);
  const lignesVues = filtreDim ? lignes.filter((l) => l[filtreDim] === filtre) : lignes;

  if (!lignes.length) return null;
  let corps;
  if (reste.length === 2) {
    const [dl, dc] = reste.includes("marque") ? ["marque", reste.find((k) => k !== "marque")!] : reste;
    const rangs = [...new Set(lignesVues.map((l) => l[dl]))];
    const cols = [...new Set(lignesVues.map((l) => l[dc]))];
    const index = new Map(lignesVues.map((l) => [`${l[dl]}|${l[dc]}`, l]));
    corps = (
      <table className="tableau">
        <thead><tr><th>{libelle(dl)}</th>{cols.map((c) => <th key={String(c)} className="nombre">{libelleModalite(dc, c, ctx)}</th>)}</tr></thead>
        <tbody>
          {rangs.map((r) => (
            <tr key={String(r)} className={dl === "marque" && ctx.estANous(String(r)) ? "bg-accent-50 font-medium" : ""}>
              <td>{libelleModalite(dl, r, ctx)}</td>
              {cols.map((c) => {
                const l = index.get(`${r}|${c}`);
                return <td key={String(c)} className="nombre" title={l ? infobulle(l, valeur) : undefined}>{l ? formatValeur(l, valeur) : "—"}</td>;
              })}
            </tr>
          ))}
        </tbody>
      </table>
    );
  } else {
    corps = (
      <table className="tableau">
        <thead><tr>{reste.map((d) => <th key={d}>{libelle(d)}</th>)}{valeurs.map((v) => <th key={v} className="nombre">{libelle(v)}</th>)}</tr></thead>
        <tbody>
          {lignesVues.map((l, i) => (
            <tr key={i} className={reste.includes("marque") && ctx.estANous(String(l.marque)) ? "bg-accent-50 font-medium" : ""}>
              {reste.map((d) => <td key={d}>{libelleModalite(d, l[d], ctx)}</td>)}
              {valeurs.map((v) => <td key={v} className="nombre" title={infobulle(l, v)}>{formatValeur(l, v)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    );
  }
  return (
    <section className="space-y-2">
      <div className="flex flex-wrap items-center gap-3">
        <h4 className="titre-carte !mb-0">{libelle(nom)}</h4>
        {filtreDim && (
          <select className="rounded border border-slate-300 px-2 py-1 text-sm" value={String(filtre)}
            onChange={(ev) => setFiltre(modalitesFiltre.find((m) => String(m) === ev.target.value))}>
            {modalitesFiltre.map((m) => <option key={String(m)} value={String(m)}>{libelleModalite(filtreDim, m, ctx)}</option>)}
          </select>
        )}
        {reste.length === 2 && valeurs.length > 1 && (
          <select className="rounded border border-slate-300 px-2 py-1 text-sm" value={valeur} onChange={(ev) => setValeur(ev.target.value)}>
            {valeurs.map((v) => <option key={v} value={v}>{libelle(v)}</option>)}
          </select>
        )}
      </div>
      <div className="overflow-x-auto">{corps}</div>
    </section>
  );
}

function CartePerceptuelle({ etude, ctx }: { etude: Etude; ctx: Contexte }) {
  const marques = etude.tableaux.marques ?? [];
  const ideaux = etude.tableaux.ideaux ?? [];
  const axes = [...new Set(marques.map((l) => String(l.axe)))];
  const [ax, setAx] = useState(axes[0]);
  const [ay, setAy] = useState(axes[1] ?? axes[0]);
  const coord = (lignes: Ligne[], cle: string, id: string, axe: string) =>
    Number(lignes.find((l) => l[cle] === id && l.axe === axe)?.coordonnee ?? 0);
  const points: Point[] = [
    ...[...new Set(marques.map((l) => String(l.marque)))].map((b): Point => {
      const f = ctx.entrepriseDe(b);
      return {
        id: b, nom: ctx.nomMarque(b), x: coord(marques, "marque", b, ax), y: coord(marques, "marque", b, ay), type: "marque",
        couleur: f ? couleurEntreprise(ctx.entreprises, f) : GRIS, detail: f ? ctx.nomEntreprise(f) : undefined,
      };
    }),
    ...[...new Set(ideaux.map((l) => String(l.segment)))].map((s): Point => ({
      id: `ideal-${s}`, nom: libelle(s), x: coord(ideaux, "segment", s, ax), y: coord(ideaux, "segment", s, ay), type: "ideal", couleur: GRIS,
    })),
  ];
  return (
    <section className="space-y-2">
      <div className="flex flex-wrap items-center gap-3">
        <h4 className="titre-carte !mb-0">Carte perceptuelle</h4>
        <label className="text-sm text-slate-600">Horizontal{" "}
          <select className="rounded border border-slate-300 px-2 py-1 text-sm" value={ax} onChange={(e) => setAx(e.target.value)}>
            {axes.map((a) => <option key={a} value={a}>{libelle(a)}</option>)}
          </select>
        </label>
        <label className="text-sm text-slate-600">Vertical{" "}
          <select className="rounded border border-slate-300 px-2 py-1 text-sm" value={ay} onChange={(e) => setAy(e.target.value)}>
            {axes.map((a) => <option key={a} value={a}>{libelle(a)}</option>)}
          </select>
        </label>
      </div>
      <Carte points={points} axeX={libelle(ax)} axeY={libelle(ay)} />
      <p className="text-xs text-slate-500">
        Disques : marques (couleur de l'entreprise). Cercles pointillés : points idéaux des segments. Une marque proche de l'idéal d'un
        segment est préférée par ce segment, à prix égal. Les coordonnées exactes sont dans les tableaux ci-dessous.
      </p>
    </section>
  );
}
