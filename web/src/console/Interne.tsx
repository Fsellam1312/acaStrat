// Résultats internes d'une période simulée, réservés à l'enseignant : marché réel (population, idéaux, parts),
// marques (prix, perceptions, notoriété), entreprises (comptes, budget, dette), raisonnement des bots, brouillons refusés.

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api";
import { Chargement, Message } from "../commun";
import { libelle } from "../equipe/libelles";
import { fmt } from "../format";

type Segment = {
  segment: string; marche: string; population: number; potentiel: number; ventes: number; penetration: number;
  prix_ideal: number | null; prix_paye: number | null; ideal: Record<string, number>; importances: Record<string, number>;
  parts: Record<string, number>;
};
type Marque = {
  marque: string; nom: string; entreprise: string; marche: string; statut: string; prix: number | null;
  attributs: Record<string, number>; perceptions: Record<string, number>; notoriete: Record<string, number>;
  ventes: number; ventes_segments: Record<string, number>; chiffre_affaires: number; contribution: number;
};
type Entreprise = {
  entreprise: string; nom: string; chiffre_affaires: number; contribution_nette: number; budget: number; budget_suivant: number;
  indice: number | null; dette: number; coupes: number;
};
type Interne = {
  periode: number; alternatives_gratuites: number; croissance_pib: number;
  evenements: { id: string; libelle: string; periode_annonce: number; periode_effet: number }[];
  segments: Segment[]; marques: Marque[]; entreprises: Entreprise[];
  indice_final?: Record<string, { indice: number }>;
};
type Console = {
  bots?: Record<string, { libelle: string; raisonnement: string[] }>;
  rejets?: { entreprise: string; message: string }[];
  brouillons_refuses?: Record<string, { chemin: string; message: string }>;
};

export function Interne({ derniere }: { derniere: number }) {
  const [t, setT] = useState(derniere);
  const periode = Math.min(t, derniere);
  const interne = useQuery({ queryKey: ["console", "interne", periode], queryFn: () => api.lire<Interne>(`/api/v1/console/interne/${periode}`) });
  if (derniere < 0) return <Message type="info">Aucune période simulée.</Message>;
  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <label className="text-sm text-slate-600" htmlFor="periode-interne">Période</label>
        <select id="periode-interne" className="rounded border border-slate-300 px-2 py-1" value={periode} onChange={(e) => setT(Number(e.target.value))}>
          {Array.from({ length: derniere + 1 }, (_, i) => <option key={i} value={i}>{i === 0 ? "0 (départ)" : i}</option>)}
        </select>
        <span className="text-sm text-slate-500">Données exactes du moteur : les équipes n'en voient que des estimations, par leurs études.</span>
      </div>
      {interne.isPending ? <Chargement /> : interne.error ? <Message type="erreur">{interne.error.message}</Message> : (
        <Contenu d={interne.data} />
      )}
      {periode >= 1 && <Bots t={periode} />}
    </div>
  );
}

function Contenu({ d }: { d: Interne }) {
  const marques = Object.fromEntries(d.marques.map((m) => [m.marque, m]));
  const marches = [...new Set(d.segments.map((s) => s.marche))];
  const [marche, setMarche] = useState(marches[0]);
  const segments = d.segments.filter((s) => s.marche === marche);
  const [segment, setSegment] = useState(segments[0]?.segment);
  const seg = segments.find((s) => s.segment === segment) ?? segments[0];
  const marquesMarche = d.marques.filter((m) => m.marche === marche && m.statut === "active");
  const attributs = seg ? Object.keys(seg.ideal) : [];
  return (
    <>
      <section className="carte">
        <h2 className="titre-carte">Entreprises</h2>
        <table className="tableau">
          <thead><tr><th>Entreprise</th><th className="text-right">CA</th><th className="text-right">Contribution nette</th>
            <th className="text-right">Budget de la période</th><th className="text-right">Budget suivant</th><th className="text-right">Dette</th>
            <th className="text-right">Coupes</th><th className="text-right">Indice</th>{d.indice_final && <th className="text-right">Indice final</th>}</tr></thead>
          <tbody>
            {[...d.entreprises].sort((a, b) => (b.indice ?? 0) - (a.indice ?? 0)).map((e) => (
              <tr key={e.entreprise}>
                <td>{e.nom} <span className="text-slate-400">({e.entreprise})</span></td>
                <td className="text-right tabular-nums">{fmt.euros(e.chiffre_affaires)}</td>
                <td className="text-right tabular-nums">{fmt.euros(e.contribution_nette)}</td>
                <td className="text-right tabular-nums">{fmt.euros(e.budget)}</td>
                <td className="text-right tabular-nums">{fmt.euros(e.budget_suivant)}</td>
                <td className="text-right tabular-nums">{e.dette ? fmt.euros(e.dette) : "—"}</td>
                <td className="text-right tabular-nums">{e.coupes || "—"}</td>
                <td className="text-right tabular-nums">{fmt.entier(e.indice)}</td>
                {d.indice_final && <td className="text-right font-semibold tabular-nums">{fmt.entier(d.indice_final[e.entreprise]?.indice)}</td>}
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-3 text-sm text-slate-600">
          Croissance du PIB {fmt.pourcent(d.croissance_pib)} · alternatives gratuites {fmt.pourcent(d.alternatives_gratuites)}
          {d.evenements.length > 0 && <> · événements annoncés : {d.evenements.map((e) => `${e.libelle} (effet période ${e.periode_effet})`).join(", ")}</>}
        </p>
      </section>

      <section className="carte">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="titre-carte !mb-0">Segments</h2>
          <div className="flex gap-2">
            {marches.map((m) => (
              <button key={m} onClick={() => { setMarche(m); setSegment(d.segments.find((s) => s.marche === m)?.segment ?? ""); }}
                className={`rounded-md px-3 py-1 text-sm ${m === marche ? "bg-accent-600 text-white" : "bg-slate-100 text-slate-700"}`}>
                {m === "dialoq" ? "Dialoq" : m === "codeq" ? "Codeq" : m}
              </button>
            ))}
          </div>
        </div>
        <table className="tableau">
          <thead><tr><th>Segment</th><th className="text-right">Population</th><th className="text-right">Acheteurs potentiels</th>
            <th className="text-right">Ventes (sièges)</th><th className="text-right">Pénétration</th><th className="text-right">Prix idéal</th>
            <th className="text-right">Prix payé moyen</th><th>Premières marques (part en volume)</th></tr></thead>
          <tbody>
            {segments.map((s) => (
              <tr key={s.segment} className={s.segment === seg?.segment ? "bg-accent-50" : ""} onClick={() => setSegment(s.segment)} style={{ cursor: "pointer" }}>
                <td>{libelle(s.segment)}</td>
                <td className="text-right tabular-nums">{fmt.entier(s.population)}</td>
                <td className="text-right tabular-nums">{fmt.entier(s.potentiel)}</td>
                <td className="text-right tabular-nums">{fmt.entier(s.ventes)}</td>
                <td className="text-right tabular-nums">{fmt.pourcent(s.penetration)}</td>
                <td className="text-right tabular-nums">{fmt.prix(s.prix_ideal)}</td>
                <td className="text-right tabular-nums">{fmt.prix(s.prix_paye)}</td>
                <td className="text-sm">{Object.entries(s.parts).sort((a, b) => b[1] - a[1]).slice(0, 3)
                  .map(([b, p]) => `${marques[b]?.nom ?? b} ${fmt.pourcent(p)}`).join(" · ") || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-2 text-xs text-slate-500">Cliquez sur un segment pour comparer les perceptions des marques à son idéal.</p>
      </section>

      {seg && (
        <section className="carte">
          <h2 className="titre-carte">Perceptions des marques et idéal : {libelle(seg.segment)}</h2>
          <table className="tableau">
            <thead><tr><th>Marque</th>{attributs.map((a) => <th key={a} className="text-right">{libelle(a)}</th>)}
              <th className="text-right">Notoriété</th><th className="text-right">Prix</th><th className="text-right">Ventes au segment</th></tr></thead>
            <tbody>
              <tr className="bg-slate-50 font-semibold">
                <td>Idéal du segment</td>{attributs.map((a) => <td key={a} className="text-right tabular-nums">{fmt.decimal(seg.ideal[a])}</td>)}
                <td></td><td className="text-right tabular-nums">{fmt.prix(seg.prix_ideal)}</td><td></td>
              </tr>
              <tr className="text-slate-500">
                <td>Importance</td>{attributs.map((a) => <td key={a} className="text-right tabular-nums">{fmt.decimal(seg.importances[a])}</td>)}
                <td></td><td></td><td></td>
              </tr>
              {marquesMarche.map((m) => (
                <tr key={m.marque}>
                  <td>{m.nom} <span className="text-slate-400">({m.entreprise})</span></td>
                  {attributs.map((a) => {
                    const ecart = (m.perceptions[a] ?? 0) - (seg.ideal[a] ?? 0);
                    return <td key={a} className="text-right tabular-nums" title={`écart à l'idéal : ${fmt.decimal(ecart)}`}>
                      {fmt.decimal(m.perceptions[a])}<span className={`ml-1 text-xs ${Math.abs(ecart) > 1 ? "text-red-700" : "text-slate-400"}`}>
                        ({ecart >= 0 ? "+" : ""}{fmt.decimal(ecart)})</span></td>;
                  })}
                  <td className="text-right tabular-nums">{fmt.pourcent(m.notoriete[seg.segment])}</td>
                  <td className="text-right tabular-nums">{fmt.prix(m.prix)}</td>
                  <td className="text-right tabular-nums">{fmt.entier(m.ventes_segments[seg.segment] ?? 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      <section className="carte">
        <h2 className="titre-carte">Marques</h2>
        <table className="tableau">
          <thead><tr><th>Marque</th><th>Marché</th><th className="text-right">Prix</th><th className="text-right">Ventes (sièges)</th>
            <th className="text-right">CA</th><th className="text-right">Contribution après marketing</th></tr></thead>
          <tbody>
            {d.marques.map((m) => (
              <tr key={m.marque} className={m.statut !== "active" ? "text-slate-400" : ""}>
                <td>{m.nom} <span className="text-slate-400">({m.marque})</span>{m.statut !== "active" && " — retirée"}</td>
                <td>{m.marche === "dialoq" ? "Dialoq" : "Codeq"}</td>
                <td className="text-right tabular-nums">{fmt.prix(m.prix)}</td>
                <td className="text-right tabular-nums">{fmt.entier(m.ventes)}</td>
                <td className="text-right tabular-nums">{fmt.euros(m.chiffre_affaires)}</td>
                <td className="text-right tabular-nums">{fmt.euros(m.contribution)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}

function Bots({ t }: { t: number }) {
  const premiere = useQuery({ queryKey: ["console", "etat"], queryFn: () => api.lire<{ session: { places: Record<string, string> } }>("/api/v1/console/etat") });
  const f = Object.keys(premiere.data?.session.places ?? {})[0];
  const r = useQuery({
    queryKey: ["console", "rapport", t, f],
    queryFn: () => api.lire<{ console: Console }>(`/api/v1/console/rapports/${t}/${f}`),
    enabled: !!f,
  });
  const c = r.data?.console;
  if (!c) return null;
  const refus = Object.entries(c.brouillons_refuses ?? {});
  return (
    <section className="carte space-y-4">
      <h2 className="titre-carte">Bots et contrôles de la période {t}</h2>
      {refus.length > 0 && (
        <Message type="erreur">
          Brouillons refusés à la clôture (l'équipe a été jouée en reconduction) :{" "}
          {refus.map(([e, x]) => `${e} — ${x.message} (${x.chemin})`).join(" ; ")}
        </Message>
      )}
      {(c.rejets ?? []).length > 0 && <Message type="info">Jeux de bots rejetés : {c.rejets!.map((x) => `${x.entreprise} — ${x.message}`).join(" ; ")}</Message>}
      {Object.entries(c.bots ?? {}).map(([e, b]) => (
        <details key={e} className="rounded border border-slate-200 p-3">
          <summary className="cursor-pointer font-medium">{e} · {b.libelle}</summary>
          <ul className="mt-2 space-y-1 text-sm text-slate-700">
            {b.raisonnement.map((l, i) => <li key={i}>{l.replace(/^\[[^\]]*\]\s*/, "")}</li>)}
          </ul>
        </details>
      ))}
      {Object.keys(c.bots ?? {}).length === 0 && refus.length === 0 && <p className="text-sm text-slate-500">Aucun bot dans cette partie ; aucun brouillon refusé.</p>}
    </section>
  );
}
