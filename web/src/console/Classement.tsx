// Classement à projeter en classe après chaque publication : podium, classement complet avec l'évolution des rangs,
// faits marquants de la période et courbe de l'indice. Uniquement des informations publiques (celles que reçoivent
// toutes les équipes). Flèches ← → : période précédente ou suivante ; Échap : retour à la console.
import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api";
import { couleurEntreprise, Courbes } from "../equipe/rapports/graphiques";
import { fmt } from "../format";

type Ligne = { entreprise: string; indice: number; chiffre_affaires: number; contribution_nette: number };
type Periode = { periode: number; lancements: { entreprise: string; nom: string }[]; entreprises: Ligne[] };
type DonneesClassement = { session: string; publiee: number; nb_periodes: number; statut: string; entrainement: boolean;
  noms: Record<string, string>; humains: string[]; periodes: Periode[] };

const millions = (x: number) => `${fmt.decimal(Math.round(x / 1e5) / 10)} M€`;

function Variation({ valeur, format }: { valeur: number | null; format: (x: number) => string }) {
  if (valeur == null) return null; // première période jouée : rien à comparer
  if (Math.abs(valeur) < 1e-9) return <span className="text-slate-500">=</span>;
  return valeur > 0
    ? <span className="text-emerald-700">▲ {format(valeur)}</span>
    : <span className="text-red-700">▼ {format(-valeur)}</span>;
}

export function ProjectionClassement({ fermer }: { fermer: () => void }) {
  const q = useQuery({ queryKey: ["console", "classement"], queryFn: () => api.lire<DonneesClassement>("/api/v1/console/classement") });
  const [choix, setChoix] = useState<number | null>(null);
  // La période 0 n'a pas d'indice (rien n'a encore été joué) : le classement commence à la période 1.
  const jouees = useMemo(() => q.data?.periodes.filter((p) => p.periode > 0) ?? [], [q.data]);
  const n = jouees.length;
  const i = Math.min(choix ?? n - 1, n - 1);

  useEffect(() => {
    const touche = (e: KeyboardEvent) => {
      if (e.key === "Escape") fermer();
      if (e.key === "ArrowLeft") setChoix(Math.max(0, i - 1));
      if (e.key === "ArrowRight") setChoix(Math.min(n - 1, i + 1));
    };
    window.addEventListener("keydown", touche);
    return () => window.removeEventListener("keydown", touche);
  }, [fermer, i, n]);

  const d = q.data;
  const vue = useMemo(() => {
    if (!d || i < 0) return null;
    const p = jouees[i];
    const avant = i > 0 ? jouees[i - 1] : null;
    const tri = (x: Periode) => [...x.entreprises].sort((a, b) => b.indice - a.indice);
    const classement = tri(p);
    const rangAvant = avant ? Object.fromEntries(tri(avant).map((e, k) => [e.entreprise, k])) : {};
    const indiceAvant = avant ? Object.fromEntries(avant.entreprises.map((e) => [e.entreprise, e.indice])) : {};
    const lignes = classement.map((e, k) => ({
      ...e, rang: k + 1,
      gainRang: avant && e.entreprise in rangAvant ? rangAvant[e.entreprise] - k : null,
      gainIndice: avant && e.entreprise in indiceAvant ? e.indice - indiceAvant[e.entreprise] : null,
    }));
    const progression = avant ? [...lignes].sort((a, b) => (b.gainIndice ?? 0) - (a.gainIndice ?? 0))[0] : null;
    const ventes = [...lignes].sort((a, b) => b.chiffre_affaires - a.chiffre_affaires)[0];
    const rentable = [...lignes].sort((a, b) => b.contribution_nette - a.contribution_nette)[0];
    return { p, lignes, progression, ventes, rentable, max: Math.max(...lignes.map((e) => e.indice), 1) };
  }, [d, i, jouees]);

  const toutes = d ? Object.keys(d.noms).filter((f) => d.periodes.some((p) => p.entreprises.some((e) => e.entreprise === f))) : [];
  const nom = (f: string) => d?.noms[f] ?? f;
  const bot = (f: string) => d && !d.humains.includes(f);

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-fond">
      <div className="pointer-events-none fixed inset-0 bg-[radial-gradient(60rem_30rem_at_15%_-10%,rgb(91_92_240/0.25),transparent_60%),radial-gradient(50rem_30rem_at_100%_0%,rgb(34_211_238/0.14),transparent_60%)]" />
      <div className="relative mx-auto flex min-h-full max-w-7xl flex-col gap-8 p-6 sm:p-10">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="font-mono text-sm uppercase tracking-[0.3em] text-accent-300">
              {d?.session}{d?.entrainement ? " · entraînement" : ""}
            </div>
            <h1 className="mt-2 text-4xl font-bold tracking-tight sm:text-5xl">
              <span className="degrade">Classement</span>{" "}
              <span className="text-slate-900">{vue ? `· période ${vue.p.periode}` : ""}</span>
            </h1>
          </div>
          <div className="flex items-center gap-2">
            <button className="bouton-secondaire" disabled={i <= 0} onClick={() => setChoix(i - 1)}>←</button>
            <span className="font-mono text-sm text-slate-500">{vue ? `P${vue.p.periode} / ${d?.nb_periodes}` : ""}</span>
            <button className="bouton-secondaire" disabled={i >= n - 1} onClick={() => setChoix(i + 1)}>→</button>
            <button className="bouton-secondaire ml-2" onClick={fermer}>Fermer</button>
          </div>
        </header>

        {q.isPending && <p className="font-mono text-slate-500">Chargement…</p>}
        {q.error && <p className="text-red-700">{q.error.message}</p>}
        {d && !q.isPending && n === 0 && (
          <section className="carte apparition !p-10 text-center">
            <p className="text-3xl font-semibold text-slate-900">Toutes les entreprises partent du même point.</p>
            <p className="mt-3 text-lg text-slate-500">Le classement apparaîtra ici après la publication de la première période. À vous de jouer !</p>
          </section>
        )}
        {d && vue && (
          <>
            {/* Podium */}
            <section key={`podium-${i}`} className="grid gap-4 md:grid-cols-3">
              {vue.lignes.slice(0, 3).map((e, k) => (
                <div key={e.entreprise}
                  className={`apparition carte relative overflow-hidden !p-6 ${k === 0 ? "md:order-2 md:-mt-3 shadow-[0_0_60px_rgb(91_92_240/0.35)]" : k === 1 ? "md:order-1" : "md:order-3"}`}
                  style={{ animationDelay: `${(2 - k) * 140}ms` }}>
                  <div className="absolute inset-x-0 top-0 h-1" style={{ background: couleurEntreprise(toutes, e.entreprise) }} />
                  <div className="flex items-start justify-between">
                    <span className={`font-mono text-6xl font-bold ${k === 0 ? "degrade" : "text-slate-400"}`}>{e.rang}</span>
                    <span className="font-mono text-lg"><Variation valeur={e.gainRang} format={(x) => `${x} place${x > 1 ? "s" : ""}`} /></span>
                  </div>
                  <div className="mt-3 truncate text-2xl font-semibold text-slate-900">
                    {nom(e.entreprise)} {bot(e.entreprise) && <span className="align-middle font-mono text-xs text-slate-500">BOT</span>}
                  </div>
                  <div className="mt-1 font-mono text-4xl font-bold tabular-nums text-slate-900">{fmt.decimal(Math.round(e.indice))}</div>
                  <div className="font-mono text-sm text-slate-500">indice{e.gainIndice != null && " · "}<Variation valeur={e.gainIndice} format={(x) => fmt.decimal(Math.round(x))} /></div>
                </div>
              ))}
            </section>

            <div className="grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
              {/* Classement complet */}
              <section key={`liste-${i}`} className="carte !p-6">
                <h2 className="titre-carte">Toutes les entreprises</h2>
                <ol className="space-y-3">
                  {vue.lignes.map((e, k) => (
                    <li key={e.entreprise} className="apparition grid grid-cols-[2.5rem_minmax(0,1fr)_6rem_5.5rem] items-center gap-3"
                      style={{ animationDelay: `${300 + k * 90}ms` }}>
                      <span className="font-mono text-2xl font-bold text-slate-500">{e.rang}</span>
                      <div className="min-w-0">
                        <div className="truncate text-lg font-medium text-slate-900">
                          {nom(e.entreprise)} {bot(e.entreprise) && <span className="font-mono text-xs text-slate-500">BOT</span>}
                        </div>
                        <div className="mt-1 h-2 overflow-hidden rounded-full bg-white/5">
                          <div className="barre h-full rounded-full" style={{ width: `${(100 * Math.max(e.indice, 0)) / vue.max}%`,
                            background: couleurEntreprise(toutes, e.entreprise), animationDelay: `${400 + k * 90}ms` }} />
                        </div>
                      </div>
                      <span className="text-right font-mono text-xl font-semibold tabular-nums text-slate-900">{fmt.decimal(Math.round(e.indice))}</span>
                      <span className="text-right font-mono text-sm"><Variation valeur={e.gainRang} format={(x) => `${x}`} /></span>
                    </li>
                  ))}
                </ol>
              </section>

              {/* Faits marquants */}
              <section className="carte space-y-4 !p-6">
                <h2 className="titre-carte">Faits marquants</h2>
                {vue.progression && (vue.progression.gainIndice ?? 0) > 0 && (
                  <Fait titre="Plus forte progression" valeur={`+${fmt.decimal(Math.round(vue.progression.gainIndice ?? 0))} points`} qui={nom(vue.progression.entreprise)} />
                )}
                <Fait titre="Plus gros chiffre d'affaires" valeur={millions(vue.ventes.chiffre_affaires)} qui={nom(vue.ventes.entreprise)} />
                <Fait titre="Plus forte contribution nette" valeur={millions(vue.rentable.contribution_nette)} qui={nom(vue.rentable.entreprise)} />
                {vue.p.lancements.length > 0 && (
                  <Fait titre={vue.p.lancements.length > 1 ? "Lancements" : "Lancement"} qui=""
                    valeur={vue.p.lancements.map((l) => `${l.nom} (${nom(l.entreprise)})`).join(" · ")} />
                )}
              </section>
            </div>

            {n > 1 && (
              <section className="carte !p-6">
                <h2 className="titre-carte">Indice de performance au fil des périodes</h2>
                <Courbes hauteur={200} periodes={jouees.slice(0, i + 1).map((p) => p.periode)} format={(x) => fmt.decimal(x == null ? null : Math.round(x))}
                  series={toutes.map((f) => ({ id: f, nom: nom(f), couleur: couleurEntreprise(toutes, f),
                    valeurs: jouees.slice(0, i + 1).map((p) => p.entreprises.find((e) => e.entreprise === f)?.indice ?? null) }))} />
              </section>
            )}
            <p className="text-center font-mono text-xs text-slate-500">← → pour changer de période · Échap pour revenir à la console</p>
          </>
        )}
      </div>
    </div>
  );
}

function Fait({ titre, valeur, qui }: { titre: string; valeur: string; qui: string }) {
  return (
    <div className="rounded-xl border border-white/[0.07] bg-white/[0.03] px-4 py-3">
      <div className="font-mono text-xs uppercase tracking-[0.12em] text-slate-500">{titre}</div>
      <div className="mt-1 text-xl font-semibold text-slate-900">{qui}</div>
      <div className="font-mono text-accent-300">{valeur}</div>
    </div>
  );
}
