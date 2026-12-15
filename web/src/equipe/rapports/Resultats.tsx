import { useMemo, useState } from "react";
import { useQueries, useQuery } from "@tanstack/react-query";
import { api } from "../../api";
import { Chargement, Message } from "../../commun";
import { Etudes } from "./Etudes";
import { Analyse, Comptes, Marches, Operations, RD, Synthese, Tendances } from "./sections";
import type { Contexte, Rapport, Regles } from "./types";

const ONGLETS = [
  ["synthese", "Synthèse"],
  ["marches", "Marchés"],
  ["etudes", "Études"],
  ["comptes", "Comptes"],
  ["operations", "Opérations"],
  ["rd", "R&D"],
  ["analyse", "Analyse"],
  ["tendances", "Tendances"],
] as const;
type Onglet = (typeof ONGLETS)[number][0];

const lireRapport = (t: number) => api.lire<Rapport>(`/api/v1/equipe/rapports/${t}`);

export function Resultats({ entreprise, publiee }: { entreprise: string; publiee: number }) {
  const [periodeChoisie, setPeriode] = useState<number | null>(null);
  const [onglet, setOnglet] = useState<Onglet>("synthese");
  const periode = periodeChoisie ?? publiee;
  const regles = useQuery({ queryKey: ["equipe", "regles"], queryFn: () => api.lire<Regles>("/api/v1/equipe/regles"), staleTime: Infinity });
  const rapport = useQuery({ queryKey: ["equipe", "rapport", periode], queryFn: () => lireRapport(periode), staleTime: Infinity });
  const tous = useQueries({
    queries: onglet === "tendances"
      ? Array.from({ length: publiee + 1 }, (_, t) => ({ queryKey: ["equipe", "rapport", t], queryFn: () => lireRapport(t), staleTime: Infinity }))
      : [],
  });

  const donnees = rapport.data;
  const ctx = useMemo((): Contexte | null => {
    if (!donnees) return null;
    const noms = new Map<string, [string, string]>();
    for (const m of Object.values(donnees.actualites.marches)) for (const b of m.marques) noms.set(b.marque, [b.nom, b.entreprise]);
    for (const p of donnees.rapport.projets) if (!noms.has(p.id)) noms.set(p.id, [p.nom, entreprise]);
    const r = regles.data;
    const attributs = Object.values(r?.marches ?? {}).reduce<Record<string, string>>((acc, m) => {
      for (const [k, a] of Object.entries(m.attributs)) acc[k] = a.nom;
      return acc;
    }, {});
    const entreprises = r ? Object.keys(r.entreprises) : donnees.actualites.entreprises.map((e) => e.entreprise);
    return {
      entreprise,
      entreprises,
      nomMarque: (id) => noms.get(id)?.[0] ?? id,
      nomEntreprise: (id) => r?.entreprises[id] ?? id,
      nomMarche: (id) => r?.marches[id]?.nom ?? id,
      nomAttribut: (id) => attributs[id] ?? (id === "prix" ? "Prix" : id),
      entrepriseDe: (b) => noms.get(b)?.[1] ?? (b.split("-")[0] || undefined),
      estANous: (b) => (noms.get(b)?.[1] ?? b.split("-")[0]) === entreprise,
    };
  }, [donnees, regles.data, entreprise]);

  return (
    <section className="carte">
      <div className="-mx-5 -mt-5 mb-5 flex flex-wrap items-end justify-between gap-3 border-b border-slate-200 px-3 pt-2">
        <nav className="flex flex-wrap gap-1">
          {ONGLETS.map(([k, l]) => (
            <button key={k} onClick={() => setOnglet(k)}
              className={`rounded-t-md px-3 py-2 text-sm font-medium ${onglet === k ? "-mb-px border border-slate-200 border-b-white bg-white text-accent-700" : "text-slate-600 hover:text-slate-900"}`}>
              {l}
              {k === "etudes" && donnees && donnees.etudes.length > 0 && (
                <span className="ml-1.5 rounded-full bg-accent-100 px-1.5 text-xs text-accent-700">{donnees.etudes.length}</span>
              )}
            </button>
          ))}
        </nav>
        <a className="lien mb-2 text-sm" href="/api/v1/equipe/export.xlsx">Télécharger vos rapports (Excel)</a>
        {onglet !== "tendances" && (
          <div className="flex items-center gap-1 pb-2">
            <span className="mr-1 text-xs text-slate-500">Fin de période</span>
            {Array.from({ length: publiee + 1 }, (_, p) => (
              <button key={p} onClick={() => setPeriode(p)}
                className={`rounded px-2.5 py-1 text-sm ${p === periode ? "bg-accent-600 text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200"}`}>
                {p}
              </button>
            ))}
          </div>
        )}
      </div>
      {rapport.error ? <Message type="erreur">{rapport.error.message}</Message> : !donnees || !ctx ? <Chargement /> : (
        <>
          {onglet === "synthese" && <Synthese r={donnees} ctx={ctx} />}
          {onglet === "marches" && <Marches r={donnees} ctx={ctx} />}
          {onglet === "etudes" && <Etudes key={periode} etudes={donnees.etudes} ctx={ctx} />}
          {onglet === "comptes" && <Comptes r={donnees} ctx={ctx} />}
          {onglet === "operations" && <Operations r={donnees} ctx={ctx} />}
          {onglet === "rd" && <RD r={donnees} ctx={ctx} />}
          {onglet === "analyse" && <Analyse key={periode} r={donnees} ctx={ctx} />}
          {onglet === "tendances" && (tous.every((q) => q.data)
            ? <Tendances rapports={tous.map((q) => q.data!)} ctx={ctx} />
            : <Chargement />)}
        </>
      )}
    </section>
  );
}
