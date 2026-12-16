// Espace de l'équipe : un menu de sections par domaine (marché, produits, prix, communication…). Chaque section montre d'abord
// ce que l'équipe sait (rapport de la période choisie, études livrées), puis les décisions de la période qui s'y rapportent.
import type { ReactNode } from "react";
import { Chargement, Message } from "../commun";
import { fmt } from "../format";
import { BarreEtat, PanneauEnvoi, useEditeur, type EditeurValeur, type Section } from "./decisions/Decisions";
import {
  DecisionsPlanCapacite, DecisionsPositionnement, DecisionsPrix, DecisionsPub, OngletCapacite, OngletEtudes, OngletForce,
  OngletInitiatives, OngletJournal, OngletPortefeuille, OngletRD,
} from "./decisions/onglets";
import { useTousRapports, type RapportEquipe } from "./rapports/donnees";
import { Etudes } from "./rapports/Etudes";
import {
  Analyse, CapaciteServie, Comptes, DecisionsAppliquees, EffectifsCommerciaux, Environnement, MarquesDuMarche, RD, Synthese, Tendances,
  VentesParCanal, VosMarques,
} from "./rapports/sections";
import type { Contexte, Rapport } from "./rapports/types";

type InfoSection = { id: Section; titre: string; icone: string; resume: string; etudes?: string[]; groupe: string };

export const SECTIONS: InfoSection[] = [
  { id: "tableau", titre: "Tableau de bord", icone: "◈", groupe: "", resume: "Vos chiffres clés, votre rang et ce qu'il reste à faire." },
  { id: "marche", titre: "Marché", icone: "◎", groupe: "Comprendre", etudes: ["E2", "E11", "E14"],
    resume: "Taille des marchés, concurrents, environnement. Commandez ici vos études de marché." },
  { id: "positionnement", titre: "Positionnement", icone: "⌖", groupe: "Comprendre", etudes: ["E5", "E6", "E7"],
    resume: "Comment vos marques sont perçues face aux attentes des segments. Fixez vos objectifs perceptuels." },
  { id: "produits", titre: "Produits", icone: "▣", groupe: "Décider",
    resume: "Vos marques et leurs résultats. Lancez, modifiez ou retirez une marque." },
  { id: "prix", titre: "Prix", icone: "€", groupe: "Décider", resume: "Vos prix face à ceux des concurrents. Fixez le prix de chaque marque." },
  { id: "communication", titre: "Communication", icone: "◉", groupe: "Décider", etudes: ["E1", "E3", "E8", "E10", "E12"],
    resume: "Notoriété, publicité des concurrents. Budget publicitaire, cibles et médias." },
  { id: "force", titre: "Force de vente", icone: "⇄", groupe: "Décider", etudes: ["E4", "E9", "E13"],
    resume: "Ventes par canal et disponibilité. Commerciaux et budgets des canaux." },
  { id: "capacite", titre: "Capacité", icone: "▦", groupe: "Décider",
    resume: "Sièges servis, ventes perdues, coûts de service. Plans de capacité et parc GPU." },
  { id: "rd", titre: "R&D", icone: "⚗", groupe: "Décider",
    resume: "Projets en cours et achevés. Lancez de nouveaux projets : c'est la seule porte d'entrée sur un nouveau marché." },
  { id: "finances", titre: "Finances", icone: "∑", groupe: "Piloter",
    resume: "Comptes, analyse des résultats et tendances. Initiatives ponctuelles." },
  { id: "envoi", titre: "Envoi", icone: "➤", groupe: "Piloter", resume: "Budget détaillé, prévisions et remise des décisions." },
];

export function Navigation({ section, aller, etudesLivrees }: { section: Section; aller: (s: Section) => void; etudesLivrees: string[] }) {
  const e = useEditeur();
  const groupes = [...new Set(SECTIONS.map((s) => s.groupe))];
  const pastille = (s: InfoSection) => {
    const n = (s.etudes ?? []).filter((t) => etudesLivrees.includes(t)).length;
    return (
      <>
        {n > 0 && <span className="ml-auto rounded-full bg-accent-100 px-1.5 text-xs text-accent-700" title="Études livrées">{n}</span>}
        {e?.sectionErreur === s.id && <span className="ml-auto h-2 w-2 rounded-full bg-red-500" title="Décision à corriger" />}
        {s.id === "envoi" && e?.soumis && <span className="ml-auto text-xs text-emerald-700">✓</span>}
      </>
    );
  };
  return (
    <>
      {/* Ordinateur : menu latéral fixe */}
      <nav className="sticky top-24 hidden w-56 shrink-0 space-y-4 self-start lg:block" aria-label="Sections">
        {groupes.map((g) => (
          <div key={g} className="space-y-1">
            {g && <div className="px-3 font-mono text-[0.68rem] uppercase tracking-[0.2em] text-slate-400">{g}</div>}
            {SECTIONS.filter((s) => s.groupe === g).map((s) => (
              <button key={s.id} onClick={() => aller(s.id)}
                className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left text-sm transition-colors ${
                  section === s.id ? "bg-accent-600 text-white shadow-[0_0_20px_rgb(91_92_240/0.35)]" : "text-slate-700 hover:bg-slate-100"}`}>
                <span className={`w-4 text-center ${section === s.id ? "text-white" : "text-accent-300"}`} aria-hidden>{s.icone}</span>
                <span>{s.titre}</span>
                {pastille(s)}
              </button>
            ))}
          </div>
        ))}
      </nav>
      {/* Téléphone et tablette : bandeau défilant */}
      <nav className="-mx-3 flex gap-1.5 overflow-x-auto px-3 pb-1 lg:hidden" aria-label="Sections">
        {SECTIONS.map((s) => (
          <button key={s.id} onClick={() => aller(s.id)}
            className={`flex shrink-0 items-center gap-1.5 rounded-full px-3 py-1.5 text-sm ${
              section === s.id ? "bg-accent-600 text-white" : "border border-white/[0.07] bg-surface/70 text-slate-700"}`}>
            <span aria-hidden>{s.icone}</span>{s.titre}
            {e?.sectionErreur === s.id && <span className="h-2 w-2 rounded-full bg-red-500" />}
          </button>
        ))}
      </nav>
    </>
  );
}

/** Une moitié de section : « Ce que vous savez » ou « Vos décisions ». */
function Partie({ titre, sousTitre, accent = false, droite, children }: {
  titre: string; sousTitre?: string; accent?: boolean; droite?: ReactNode; children: ReactNode;
}) {
  return (
    <section className={`carte space-y-5 ${accent ? "ring-1 ring-accent-500/40" : ""}`}>
      <div className="flex flex-wrap items-end justify-between gap-3 border-b border-white/[0.07] pb-3">
        <div>
          <h2 className={`text-base font-semibold ${accent ? "text-accent-700" : "text-slate-900"}`}>{titre}</h2>
          {sousTitre && <p className="text-xs text-slate-500">{sousTitre}</p>}
        </div>
        {droite}
      </div>
      {children}
    </section>
  );
}

function ChoixPeriode({ rap }: { rap: RapportEquipe }) {
  return (
    <div className="flex flex-wrap items-center gap-1">
      <span className="mr-1 text-xs text-slate-500">Fin de période</span>
      {Array.from({ length: rap.publiee + 1 }, (_, p) => (
        <button key={p} onClick={() => rap.setPeriode(p)}
          className={`rounded px-2.5 py-1 text-sm ${p === rap.periode ? "bg-accent-600 text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200"}`}>
          {p}
        </button>
      ))}
    </div>
  );
}

type PropsSection = { section: Section; rap: RapportEquipe; aller: (s: Section) => void; terminee: boolean };

export function ContenuSection({ section, rap, aller, terminee }: PropsSection) {
  const info = SECTIONS.find((s) => s.id === section)!;
  const e = useEditeur();
  const tousActifs = section === "finances" || section === "tableau";
  const tous = useTousRapports(rap.publiee, tousActifs);

  const donnees = (contenu: (r: Rapport, ctx: Contexte) => ReactNode) => (
    <Partie titre="Ce que vous savez" sousTitre={`Résultats et études livrés à la fin de la période ${rap.periode}.`} droite={<ChoixPeriode rap={rap} />}>
      {rap.erreur ? <Message type="erreur">{rap.erreur}</Message> : !rap.donnees || !rap.ctx ? <Chargement /> : contenu(rap.donnees, rap.ctx)}
    </Partie>
  );
  const etudes = (r: Rapport, ctx: Contexte) => {
    const liste = r.etudes.filter((x) => info.etudes?.includes(x.type));
    return (
      <div className="space-y-3">
        <h3 className="titre-carte !mb-0">Études livrées</h3>
        <Etudes key={`${section}-${r.periode}`} etudes={liste} ctx={ctx}
          vide={<>Aucune étude de ce domaine pour cette période ({info.etudes!.join(", ")}). Commandez-les dans la section{" "}
            <button className="lien" onClick={() => aller("marche")}>Marché</button>.</>} />
      </div>
    );
  };
  const decisions = (contenu: (e: EditeurValeur) => ReactNode) => (
    <Partie titre="Vos décisions" sousTitre={e ? `Période ${e.periode} · enregistrées automatiquement` : undefined} accent>
      {terminee ? <Message type="info">La partie est terminée : il n'y a plus de décisions à prendre. Merci !</Message>
        : !e ? <Chargement /> : contenu(e)}
    </Partie>
  );
  const p = (x: EditeurValeur) => ({ d: x.d, maj: x.maj, aide: x.aide });

  let corps: ReactNode;
  switch (section) {
    case "tableau":
      corps = <>
        {!terminee && e && <AFaire e={e} aller={aller} />}
        {donnees((r, ctx) => <Synthese r={r} ctx={ctx} />)}
        {tous && rap.ctx && tous.length >= 2 && (
          <Partie titre="Évolution" sousTitre="Toutes les périodes publiées.">
            <Tendances rapports={tous} ctx={rap.ctx} />
          </Partie>
        )}
        <Raccourcis aller={aller} />
      </>;
      break;
    case "marche":
      corps = <>
        {donnees((r, ctx) => <div className="space-y-8"><Environnement r={r} /><MarquesDuMarche r={r} ctx={ctx} />{etudes(r, ctx)}</div>)}
        {decisions((x) => <OngletEtudes {...p(x)} />)}
      </>;
      break;
    case "positionnement":
      corps = <>
        {donnees((r, ctx) => etudes(r, ctx))}
        {decisions((x) => <DecisionsPositionnement {...p(x)} />)}
      </>;
      break;
    case "produits":
      corps = <>
        {donnees((r, ctx) => <div className="space-y-8"><VosMarques r={r} ctx={ctx} /><DecisionsAppliquees r={r} ctx={ctx} /></div>)}
        {decisions((x) => <OngletPortefeuille {...p(x)} />)}
      </>;
      break;
    case "prix":
      corps = <>
        {donnees((r, ctx) => <div className="space-y-8"><VosMarques r={r} ctx={ctx} /><MarquesDuMarche r={r} ctx={ctx} /></div>)}
        {decisions((x) => <DecisionsPrix {...p(x)} />)}
      </>;
      break;
    case "communication":
      corps = <>
        {donnees((r, ctx) => <div className="space-y-8"><DecisionsAppliquees r={r} ctx={ctx} />{etudes(r, ctx)}</div>)}
        {decisions((x) => <DecisionsPub {...p(x)} />)}
      </>;
      break;
    case "force":
      corps = <>
        {donnees((r, ctx) => <div className="space-y-8"><VentesParCanal r={r} ctx={ctx} /><EffectifsCommerciaux r={r} ctx={ctx} />{etudes(r, ctx)}</div>)}
        {decisions((x) => <OngletForce {...p(x)} />)}
      </>;
      break;
    case "capacite":
      corps = <>
        {donnees((r, ctx) => <div className="space-y-8"><CapaciteServie r={r} ctx={ctx} /><VentesParCanal r={r} ctx={ctx} /></div>)}
        {decisions((x) => <div className="space-y-8"><DecisionsPlanCapacite {...p(x)} /><OngletCapacite {...p(x)} /></div>)}
      </>;
      break;
    case "rd":
      corps = <>
        {donnees((r, ctx) => <RD r={r} ctx={ctx} />)}
        {decisions((x) => <div className="space-y-6"><NouveauxMarches e={x} /><OngletRD {...p(x)} /></div>)}
      </>;
      break;
    case "finances":
      corps = <>
        {donnees((r, ctx) => <div className="space-y-8"><Comptes r={r} ctx={ctx} /><Analyse key={r.periode} r={r} ctx={ctx} /></div>)}
        {tous && rap.ctx && (
          <Partie titre="Tendances" sousTitre="Toutes les périodes publiées."><Tendances rapports={tous} ctx={rap.ctx} /></Partie>
        )}
        {decisions((x) => (
          <div className="space-y-4">
            {x.prets.map((pr, i) => (
              <Message key={i} type="info">
                L'animateur vous a accordé un prêt de {fmt.euros(pr.montant)} au taux de {fmt.pourcent(pr.taux)} sur {pr.duree} périodes. Il est déjà inclus dans votre budget.
              </Message>
            ))}
            <OngletInitiatives {...p(x)} />
          </div>
        ))}
      </>;
      break;
    case "envoi":
      corps = terminee ? <Message type="info">La partie est terminée. Merci !</Message> : <>
        <PanneauEnvoi aller={aller} />
        {e && (
          <Partie titre="Journal de prévisions" sousTitre="Facultatif : comparé au réalisé dans la section Finances (analyse).">
            <OngletJournal journal={e.journal} setJournal={e.setJournal} marques={e.marques} />
          </Partie>
        )}
      </>;
      break;
  }

  return (
    <div className="space-y-5">
      <header>
        <h1 className="flex items-center gap-3 text-2xl font-semibold tracking-tight text-slate-900">
          <span className="text-accent-300" aria-hidden>{info.icone}</span>{info.titre}
        </h1>
        <p className="mt-1 text-sm text-slate-500">{info.resume}</p>
      </header>
      {!terminee && section !== "envoi" && <BarreEtat aller={aller} />}
      {corps}
    </div>
  );
}

/** Tableau de bord : où en est l'équipe pour la période en cours. */
function AFaire({ e, aller }: { e: EditeurValeur; aller: (s: Section) => void }) {
  const v = e.validation;
  const reste = v ? e.aide.budget - v.engagements_avant : null;
  const etapes: [boolean, string, Section][] = [
    [e.d.etudes.length > 0, `Études commandées : ${e.d.etudes.length}`, "marche"],
    [!e.erreur, e.erreur ? `À corriger : ${e.erreur.message}` : "Décisions valides", e.sectionErreur ?? "envoi"],
    [reste != null && reste >= 0, reste == null ? "Budget en cours de contrôle" : reste < 0 ? `Budget dépassé de ${fmt.euros(-reste)}` : `Budget : ${fmt.euros(reste)} non engagé (perdu s'il n'est pas dépensé)`, "envoi"],
    [e.soumis, e.soumis ? "Décisions remises" : "Décisions pas encore remises", "envoi"],
  ];
  return (
    <section className="carte">
      <h2 className="titre-carte">Période {e.periode} : où en êtes-vous ?</h2>
      <ul className="grid gap-2 sm:grid-cols-2">
        {etapes.map(([ok, texte, cible], i) => (
          <li key={i}>
            <button onClick={() => aller(cible)} className="flex w-full items-start gap-2 rounded-lg px-3 py-2 text-left text-sm hover:bg-slate-100">
              <span className={ok ? "text-emerald-700" : "text-amber-700"}>{ok ? "✓" : "○"}</span>
              <span className="text-slate-700">{texte}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Raccourcis({ aller }: { aller: (s: Section) => void }) {
  return (
    <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
      {SECTIONS.filter((s) => s.id !== "tableau").map((s) => (
        <button key={s.id} onClick={() => aller(s.id)} className="carte !p-4 text-left transition-colors hover:ring-1 hover:ring-accent-500/40">
          <div className="flex items-center gap-2 font-semibold text-slate-900"><span className="text-accent-300" aria-hidden>{s.icone}</span>{s.titre}</div>
          <p className="mt-1 text-xs leading-relaxed text-slate-500">{s.resume}</p>
        </button>
      ))}
    </section>
  );
}

/** Marchés où l'équipe n'a encore ni marque ni projet : la R&D est la seule porte d'entrée. */
function NouveauxMarches({ e }: { e: EditeurValeur }) {
  const absents = Object.entries(e.aide.regles.marches).filter(([k]) =>
    !e.marques.some((m) => m.marche === k) && !e.aide.projets_en_cours.some((p) => p.marche === k)
    && !e.aide.projets_acheves.some((p) => p.marche === k) && !e.d.rd.some((p) => p.marche === k));
  if (!absents.length) return null;
  return (
    <div className="space-y-2">
      {absents.map(([k, m]) => (
        <Message key={k} type="info">
          <strong>Entrer sur {m.nom}</strong> : vous n'y avez encore aucune marque. Il faut d'abord un projet R&D sur ce marché ; une fois achevé,
          vous pourrez y lancer une marque (section Produits).
        </Message>
      ))}
    </div>
  );
}
