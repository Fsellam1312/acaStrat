import type { ReactNode } from "react";
import { STATUTS } from "./format";

export function Entete({ titre, sousTitre, droite, large = false }: { titre: string; sousTitre?: string; droite?: ReactNode; large?: boolean }) {
  return (
    <header className="z-30 border-b sm:sticky sm:top-0 border-white/[0.07] bg-fond/70 backdrop-blur-xl">
      <div className={`mx-auto flex ${large ? "max-w-[92rem]" : "max-w-6xl"} flex-wrap items-center justify-between gap-x-4 gap-y-2 px-3 py-3 sm:px-6`}>
        <div className="flex min-w-0 items-center gap-3">
          <span className="logo">acaStrat</span>
          <div>
            <div className="truncate font-semibold text-slate-900">{titre}</div>
            {sousTitre && <div className="truncate font-mono text-xs text-slate-500">{sousTitre}</div>}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2 sm:gap-3">{droite}</div>
      </div>
    </header>
  );
}

const COULEURS: Record<string, string> = {
  ouverte: "border-emerald-400/30 bg-emerald-400/10 text-emerald-700 [&>i]:bg-emerald-400 [&>i]:animate-pulse",
  calcul: "border-amber-400/30 bg-amber-400/10 text-amber-800 [&>i]:bg-amber-400 [&>i]:animate-pulse",
  simulee: "border-sky-400/30 bg-sky-400/10 text-sky-800 [&>i]:bg-sky-400",
  terminee: "border-white/10 bg-white/5 text-slate-600 [&>i]:bg-slate-500",
};

export function Statut({ statut }: { statut: string }) {
  return (
    <span className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${COULEURS[statut] ?? "border-white/10 bg-white/5"}`}>
      <i className="size-1.5 rounded-full shadow-[0_0_8px_currentColor]" />
      {STATUTS[statut] ?? statut}
    </span>
  );
}

export function Message({ type, children }: { type: "erreur" | "info" | "succes"; children: ReactNode }) {
  const c = { erreur: "border-red-400/30 bg-red-500/10 text-red-800", info: "border-sky-400/25 bg-sky-400/[0.07] text-sky-800", succes: "border-emerald-400/30 bg-emerald-400/10 text-emerald-800" }[type];
  return <div className={`rounded-xl border px-4 py-3 text-sm ${c}`}>{children}</div>;
}

export function Chargement() {
  return <div className="flex items-center justify-center gap-3 p-10 font-mono text-sm text-slate-500"><span className="size-4 animate-spin rounded-full border-2 border-accent-500 border-t-transparent" />Chargement…</div>;
}

export function Indicateur({ libelle, valeur, aide }: { libelle: string; valeur: string; aide?: string }) {
  return (
    <div className="relative overflow-hidden rounded-xl border border-white/[0.07] bg-gradient-to-br from-surface-haute to-surface px-4 py-3">
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-accent-500/60 to-transparent" />
      <div className="font-mono text-[0.68rem] font-medium uppercase tracking-[0.1em] text-slate-500">{libelle}</div>
      <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-slate-900">{valeur}</div>
      {aide && <div className="mt-1 text-xs text-slate-500">{aide}</div>}
    </div>
  );
}
