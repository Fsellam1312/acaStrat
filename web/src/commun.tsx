import type { ReactNode } from "react";
import { STATUTS } from "./format";

export function Entete({ titre, sousTitre, droite, large = false }: { titre: string; sousTitre?: string; droite?: ReactNode; large?: boolean }) {
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className={`mx-auto flex ${large ? "max-w-7xl" : "max-w-6xl"} flex-wrap items-center justify-between gap-x-4 gap-y-2 px-3 py-3 sm:px-6`}>
        <div className="flex min-w-0 items-center gap-3">
          <span className="rounded bg-accent-600 px-2 py-1 text-sm font-bold tracking-tight text-white">acaStrat</span>
          <div>
            <div className="font-semibold text-slate-800">{titre}</div>
            {sousTitre && <div className="text-xs text-slate-500">{sousTitre}</div>}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2 sm:gap-3">{droite}</div>
      </div>
    </header>
  );
}

const COULEURS: Record<string, string> = {
  ouverte: "bg-emerald-100 text-emerald-800",
  calcul: "bg-amber-100 text-amber-800",
  simulee: "bg-sky-100 text-sky-800",
  terminee: "bg-slate-200 text-slate-700",
};

export function Statut({ statut }: { statut: string }) {
  return (
    <span className={`rounded-full px-3 py-1 text-xs font-medium ${COULEURS[statut] ?? "bg-slate-100"}`}>
      {STATUTS[statut] ?? statut}
    </span>
  );
}

export function Message({ type, children }: { type: "erreur" | "info" | "succes"; children: ReactNode }) {
  const c = { erreur: "border-red-200 bg-red-50 text-red-800", info: "border-sky-200 bg-sky-50 text-sky-800", succes: "border-emerald-200 bg-emerald-50 text-emerald-800" }[type];
  return <div className={`rounded-md border px-4 py-3 text-sm ${c}`}>{children}</div>;
}

export function Chargement() {
  return <div className="p-10 text-center text-sm text-slate-500">Chargement…</div>;
}

export function Indicateur({ libelle, valeur, aide }: { libelle: string; valeur: string; aide?: string }) {
  return (
    <div className="rounded-md border border-slate-200 bg-slate-50 px-4 py-3">
      <div className="text-xs font-medium uppercase tracking-wide text-slate-500">{libelle}</div>
      <div className="mt-1 text-xl font-semibold tabular-nums text-slate-800">{valeur}</div>
      {aide && <div className="mt-1 text-xs text-slate-500">{aide}</div>}
    </div>
  );
}
