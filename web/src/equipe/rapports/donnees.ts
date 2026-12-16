import { useMemo, useState } from "react";
import { useQueries, useQuery } from "@tanstack/react-query";
import { api } from "../../api";
import type { Contexte, Rapport, Regles } from "./types";

export const lireRapport = (t: number) => api.lire<Rapport>(`/api/v1/equipe/rapports/${t}`);

/** Rapport d'une période publiée (au choix de l'équipe, la dernière par défaut) et contexte d'affichage (noms, couleurs…). */
export function useRapportEquipe(entreprise: string, publiee: number) {
  const [periodeChoisie, setPeriode] = useState<number | null>(null);
  const periode = Math.min(periodeChoisie ?? publiee, publiee);
  const regles = useQuery({ queryKey: ["equipe", "regles"], queryFn: () => api.lire<Regles>("/api/v1/equipe/regles"), staleTime: Infinity });
  const rapport = useQuery({ queryKey: ["equipe", "rapport", periode], queryFn: () => lireRapport(periode), staleTime: Infinity });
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
  return { periode, setPeriode, publiee, donnees, ctx, erreur: rapport.error ? rapport.error.message : null };
}

export type RapportEquipe = ReturnType<typeof useRapportEquipe>;

/** Tous les rapports publiés (pour les tendances), chargés seulement quand `actif`. */
export function useTousRapports(publiee: number, actif: boolean): Rapport[] | null {
  const tous = useQueries({
    queries: actif ? Array.from({ length: publiee + 1 }, (_, t) => ({ queryKey: ["equipe", "rapport", t], queryFn: () => lireRapport(t), staleTime: Infinity })) : [],
  });
  return actif && tous.every((q) => q.data) ? tous.map((q) => q.data!) : null;
}
