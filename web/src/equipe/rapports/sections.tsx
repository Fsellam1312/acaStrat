import { useState, type ReactNode } from "react";
import { Indicateur, Message } from "../../commun";
import { fmt } from "../../format";
import { libelle, parMarche } from "../libelles";
import { Barres, COULEURS, couleurEntreprise, Courbes, type Serie } from "./graphiques";
import type { Contexte, Rapport } from "./types";

const centimes = (x: number | null | undefined) => fmt.euros(x == null ? null : x / 100);

export function Bloc({ titre, children, note }: { titre: string; children: ReactNode; note?: ReactNode }) {
  return (
    <section className="space-y-3">
      <h3 className="titre-carte !mb-0">{titre}</h3>
      {note && <p className="text-xs leading-relaxed text-slate-500">{note}</p>}
      <div className="overflow-x-auto">{children}</div>
    </section>
  );
}

// ----------------------------------------------------------------------------------------
// Synthèse
// ----------------------------------------------------------------------------------------
export function Synthese({ r, ctx }: { r: Rapport; ctx: Contexte }) {
  const moi = r.actualites.entreprises.find((e) => e.entreprise === ctx.entreprise);
  const classement = [...r.actualites.entreprises].sort((a, b) => b.indice - a.indice);
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Indicateur libelle="Chiffre d'affaires" valeur={fmt.euros(moi?.chiffre_affaires)} />
        <Indicateur libelle="Contribution nette" valeur={fmt.euros(moi?.contribution_nette)} />
        <Indicateur libelle="Indice de performance" valeur={fmt.decimal(moi?.indice)}
          aide={moi ? `Rang ${classement.findIndex((e) => e.entreprise === ctx.entreprise) + 1} sur ${classement.length}` : undefined} />
        <Indicateur libelle="Budget de la période suivante" valeur={centimes(r.rapport.budget_suivant)} />
      </div>
      <VosMarques r={r} ctx={ctx} />
      {r.coach.actif && r.coach.affiches.length > 0 && (
        <Bloc titre="Coach">
          <div className="space-y-2">
            {r.coach.affiches.map((m) => (
              <Message key={m.id} type={m.gravite === "alerte" ? "erreur" : "info"}>
                {m.texte} <span className="text-xs opacity-70">Voir : {m.lien}.</span>
              </Message>
            ))}
          </div>
        </Bloc>
      )}
      <Bloc titre="Classement des entreprises" note="L'indice combine contribution, part de marché en valeur, croissance et renouvellement du portefeuille.">
        <table className="tableau">
          <thead><tr><th>Entreprise</th><th className="nombre">Chiffre d'affaires</th><th className="nombre">Contribution nette</th>
            {Object.keys(classement[0]?.composantes ?? {}).map((k) => <th key={k} className="nombre">{libelle(k)}</th>)}
            <th className="nombre">Indice</th></tr></thead>
          <tbody>
            {classement.map((e) => (
              <tr key={e.entreprise} className={e.entreprise === ctx.entreprise ? "bg-accent-50 font-medium" : ""}>
                <td>{ctx.nomEntreprise(e.entreprise)}</td>
                <td className="nombre">{fmt.euros(e.chiffre_affaires)}</td>
                <td className="nombre">{fmt.euros(e.contribution_nette)}</td>
                {Object.entries(e.composantes).map(([k, v]) => <td key={k} className="nombre">{fmt.decimal(v)}</td>)}
                <td className="nombre font-semibold">{fmt.decimal(e.indice)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Bloc>
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// Marchés et environnement (informations publiques)
// ----------------------------------------------------------------------------------------
/** Vos marques : prix, ventes et parts de la période. */
export function VosMarques({ r, ctx }: { r: Rapport; ctx: Contexte }) {
  return (
    <Bloc titre="Vos marques">
        <table className="tableau">
          <thead><tr><th>Marque</th><th>Marché</th><th className="nombre">Prix</th><th className="nombre">Sièges vendus</th>
            <th className="nombre">Chiffre d'affaires</th><th className="nombre">Part en volume</th><th className="nombre">Part en valeur</th></tr></thead>
          <tbody>
            {Object.entries(r.actualites.marches).flatMap(([k, m]) => m.marques.filter((b) => b.entreprise === ctx.entreprise).map((b) => (
              <tr key={b.marque}>
                <td>{b.nom} <span className="text-xs text-slate-400">{b.marque}</span></td><td>{ctx.nomMarche(k).split(" ")[0]}</td>
                <td className="nombre">{fmt.prix(b.prix)}</td><td className="nombre">{fmt.entier(b.sieges)}</td>
                <td className="nombre">{fmt.euros(b.valeur)}</td>
                <td className="nombre">{fmt.pourcent(b.part_volume)}</td><td className="nombre">{fmt.pourcent(b.part_valeur)}</td>
              </tr>
            )))}
          </tbody>
        </table>
      </Bloc>
  );
}

/** Environnement économique et événements annoncés. */
export function Environnement({ r }: { r: Rapport }) {
  const env = r.actualites.environnement;
  return (
    <div className="space-y-8">
      <Bloc titre="Environnement">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Indicateur libelle="Inflation" valeur={fmt.pourcent(env.inflation)} />
          <Indicateur libelle="Croissance du PIB" valeur={fmt.pourcent(env.croissance_pib)} aide={`Prévue l'an prochain : ${fmt.pourcent(env.croissance_pib_suivante)}`} />
          <Indicateur libelle="Prix du calcul cloud" valeur={`${fmt.decimal(env.prix_calcul.cloud)} €/UC`} aide={`L'an prochain : ${fmt.decimal(env.prix_calcul_suivant.cloud)} €/UC`} />
          <Indicateur libelle="Prix du parc GPU" valeur={`${fmt.decimal(env.prix_calcul.parc)} €/UC`} aide={`L'an prochain : ${fmt.decimal(env.prix_calcul_suivant.parc)} €/UC`} />
        </div>
      </Bloc>
      {env.evenements.length > 0 && (
        <Bloc titre="Événements annoncés">
          <ul className="space-y-1 text-sm">
            {env.evenements.map((e, i) => (
              <li key={e.id ?? i}>
                <span className="font-medium">{e.libelle ?? e.code}</span>
                {e.periode_effet != null && <span className="text-slate-500"> — effet en période {e.periode_effet}</span>}
                <span className="ml-2 text-xs text-slate-500">
                  {Object.entries(e).filter(([k]) => !["id", "code", "libelle", "type", "periode", "periode_effet", "periode_annonce"].includes(k))
                    .map(([k, v]) => `${libelle(k)} : ${typeof v === "number" ? fmt.decimal(v) : libelle(String(v))}`).join(" · ")}
                </span>
              </li>
            ))}
          </ul>
        </Bloc>
      )}
    </div>
  );
}

/** Marques présentes sur chaque marché (informations publiques), triées par part en valeur. */
export function MarquesDuMarche({ r, ctx }: { r: Rapport; ctx: Contexte }) {
  return (
    <div className="space-y-8">
      {parMarche(r.actualites.marches).map(([k, m]) => {
        const attributs = [...new Set(m.marques.flatMap((b) => Object.keys(b.attributs)))];
        return (
          <Bloc key={k} titre={ctx.nomMarche(k)}>
            <p className="mb-2 text-sm text-slate-600">
              Taille du marché : <strong>{fmt.entier(m.taille_sieges)}</strong> sièges, <strong>{fmt.euros(m.taille_valeur)}</strong>.
            </p>
            {m.marques.length === 0 ? <p className="text-sm text-slate-500">Aucune marque sur ce marché pour l'instant.</p> : (
              <table className="tableau">
                <thead><tr><th>Marque</th><th>Entreprise</th><th className="nombre">Prix</th><th className="nombre">Sièges</th>
                  <th className="nombre">Part volume</th><th className="nombre">Part valeur</th>
                  {attributs.map((a) => <th key={a} className="nombre">{ctx.nomAttribut(a)}</th>)}</tr></thead>
                <tbody>
                  {[...m.marques].sort((a, b) => b.part_valeur - a.part_valeur).map((b) => (
                    <tr key={b.marque} className={b.entreprise === ctx.entreprise ? "bg-accent-50 font-medium" : ""}>
                      <td className="whitespace-nowrap">{b.nom} <span className="text-xs text-slate-400">{b.marque}</span>
                        {b.nouvelle && <span className="ml-1 rounded bg-amber-100 px-1.5 text-xs text-amber-800">nouvelle</span>}
                        {b.modifiee && <span className="ml-1 rounded bg-sky-100 px-1.5 text-xs text-sky-800">modifiée</span>}</td>
                      <td className="whitespace-nowrap">{ctx.nomEntreprise(b.entreprise)}</td>
                      <td className="nombre">{fmt.prix(b.prix)}</td>
                      <td className="nombre">{fmt.entier(b.sieges)}</td>
                      <td className="nombre">{fmt.pourcent(b.part_volume)}</td>
                      <td className="nombre">{fmt.pourcent(b.part_valeur)}</td>
                      {attributs.map((a) => <td key={a} className="nombre">{fmt.decimal(b.attributs[a])}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Bloc>
        );
      })}
    </div>
  );
}

export function Marches({ r, ctx }: { r: Rapport; ctx: Contexte }) {
  return (
    <div className="space-y-8">
      <Environnement r={r} />
      <MarquesDuMarche r={r} ctx={ctx} />
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// Comptes
// ----------------------------------------------------------------------------------------
const LIGNES_MARQUE = ["chiffre_affaires", "cout_service", "contribution_avant_marketing", "publicite_media", "recherche_publicitaire",
  "force_commerciale", "budget_app", "budget_direct", "initiatives", "marketing", "contribution_apres_marketing"];
const LIGNES_DIVISION = ["etudes", "rd", "recrutement_licenciement", "capacite_inutilisee", "interets", "exceptionnels"];
const TOTAUX = new Set(["contribution_avant_marketing", "marketing", "contribution_apres_marketing"]);

export function Comptes({ r, ctx }: { r: Rapport; ctx: Contexte }) {
  const c = r.rapport.comptes;
  const marques = Object.keys(c.par_marque);
  const marches = Object.keys(c.par_marche);
  const div = c.division;
  return (
    <div className="space-y-8">
      <Bloc titre="Compte de résultat par marque" note="Montants de la période. Les coûts sont comptés en positif et déduits.">
        <table className="tableau">
          <thead><tr><th></th>{marques.map((b) => <th key={b} className="nombre">{ctx.nomMarque(b)}</th>)}
            {marches.map((k) => <th key={k} className="nombre">Total {ctx.nomMarche(k).split(" ")[0]}</th>)}</tr></thead>
          <tbody>
            {LIGNES_MARQUE.map((l) => (
              <tr key={l} className={TOTAUX.has(l) ? "bg-slate-50 font-semibold" : ""}>
                <td>{libelle(l)}</td>
                {marques.map((b) => <td key={b} className="nombre">{centimes(c.par_marque[b][l])}</td>)}
                {marches.map((k) => <td key={k} className="nombre">{centimes(c.par_marche[k][l])}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </Bloc>
      <Bloc titre="Compte de la division">
        <table className="tableau max-w-xl">
          <tbody>
            <tr className="font-semibold"><td>Contribution après marketing (toutes marques)</td>
              <td className="nombre">{centimes(Object.values(c.par_marche).reduce((s, m) => s + (m.contribution_apres_marketing ?? 0), 0))}</td></tr>
            {LIGNES_DIVISION.map((l) => <tr key={l}><td>− {libelle(l)}</td><td className="nombre">{centimes(div[l])}</td></tr>)}
            <tr className="bg-slate-50 font-semibold"><td>Contribution nette</td><td className="nombre">{centimes(div.contribution_nette)}</td></tr>
          </tbody>
        </table>
      </Bloc>
      <Bloc titre="Budget">
        <table className="tableau max-w-xl">
          <tbody>
            <tr><td>Budget de la période</td><td className="nombre">{centimes(r.rapport.budget_courant)}</td></tr>
            {r.rapport.validations && <>
              <tr><td>Dépenses engagées</td><td className="nombre">{centimes(r.rapport.validations.engagements_apres)}</td></tr>
              <tr><td>Non engagé (perdu)</td><td className="nombre">{centimes(r.rapport.budget_courant - r.rapport.validations.engagements_apres)}</td></tr>
            </>}
            <tr className="bg-slate-50 font-semibold"><td>Budget de la période suivante</td><td className="nombre">{centimes(r.rapport.budget_suivant)}</td></tr>
          </tbody>
        </table>
        {r.rapport.prets.length > 0 && (
          <div className="mt-3">
            <h4 className="mb-1 text-sm font-semibold">Prêts</h4>
            <ListeObjets objets={r.rapport.prets} />
          </div>
        )}
      </Bloc>
    </div>
  );
}

function ListeObjets({ objets }: { objets: Record<string, unknown>[] }) {
  const cles = [...new Set(objets.flatMap((o) => Object.keys(o)))];
  return (
    <table className="tableau">
      <thead><tr>{cles.map((k) => <th key={k}>{libelle(k)}</th>)}</tr></thead>
      <tbody>{objets.map((o, i) => <tr key={i}>{cles.map((k) => <td key={k}>{typeof o[k] === "number" ? fmt.decimal(o[k] as number) : String(o[k] ?? "—")}</td>)}</tr>)}</tbody>
    </table>
  );
}

// ----------------------------------------------------------------------------------------
// Opérations : décisions appliquées, ventes par canal, capacité, force commerciale
// ----------------------------------------------------------------------------------------
/** Ce que le moteur a joué : prix, plans, publicité après les règles et les coupes. */
export function DecisionsAppliquees({ r, ctx }: { r: Rapport; ctx: Contexte }) {
  const rap = r.rapport;
  const v = rap.validations;
  const mix = rap.decisions?.formulaires?.mix as Record<string, { prix: number; plan_capacite: number; pub: { budget: number } }> | undefined;
  return (
    <>
      {(mix || v) && (
        <Bloc titre="Décisions appliquées" note="Ce que le moteur a effectivement joué, après les règles (variation de prix, prix minimal) et les éventuelles coupes budgétaires.">
          {v?.decisions_par_defaut && <div className="mb-2"><Message type="erreur">Vos décisions n'étaient pas valides à la clôture : les décisions de la période précédente ont été reconduites.</Message></div>}
          {mix && (
            <table className="tableau">
              <thead><tr><th>Marque</th><th className="nombre">Prix</th><th className="nombre">Plan de capacité</th><th className="nombre">Budget publicitaire</th></tr></thead>
              <tbody>
                {Object.entries(mix).map(([b, m]) => (
                  <tr key={b}><td>{ctx.nomMarque(b)}</td><td className="nombre">{fmt.prix(m.prix)}</td>
                    <td className="nombre">{fmt.entier(m.plan_capacite)}</td><td className="nombre">{fmt.euros(m.pub.budget)}</td></tr>
                ))}
              </tbody>
            </table>
          )}
          {v && v.ecretages.length > 0 && (
            <ul className="mt-2 space-y-1 text-sm text-amber-900">
              {v.ecretages.map((e, i) => <li key={i}>Prix de {ctx.nomMarque(e.marque)} : {fmt.prix(e.demande)} demandé, {fmt.prix(e.applique)} appliqué.</li>)}
            </ul>
          )}
          {v && v.coupes.length > 0 && (
            <ul className="mt-2 space-y-1 text-sm text-red-800">
              {v.coupes.map((c, i) => <li key={i}>Coupe de {centimes(c.montant)} : {libelle(c.categorie)}{c.ref && !c.ref.includes(":") ? ` (${ctx.nomMarque(c.ref)})` : ""}</li>)}
            </ul>
          )}
        </Bloc>
      )}
    </>
  );
}

/** Ventes par canal et ventes perdues. */
export function VentesParCanal({ r, ctx }: { r: Rapport; ctx: Contexte }) {
  const rap = r.rapport;
  const marques = Object.keys(rap.ventes_canal);
  const canaux = [...new Set(marques.flatMap((b) => Object.keys(rap.ventes_canal[b])))];
  return (
    <>
      <Bloc titre="Ventes par canal (sièges)">
        <table className="tableau">
          <thead><tr><th>Marque</th>{canaux.map((k) => <th key={k} className="nombre">{libelle(k)}</th>)}<th className="nombre">Total</th><th className="nombre">Ventes perdues</th></tr></thead>
          <tbody>
            {marques.map((b) => (
              <tr key={b}><td>{ctx.nomMarque(b)}</td>
                {canaux.map((k) => <td key={k} className="nombre">{fmt.entier(rap.ventes_canal[b][k])}</td>)}
                <td className="nombre font-semibold">{fmt.entier(Object.values(rap.ventes_canal[b]).reduce((s, x) => s + x, 0))}</td>
                <td className={`nombre ${(rap.ventes_perdues[b] ?? 0) > 0 ? "text-red-700" : ""}`}>{fmt.entier(rap.ventes_perdues[b])}</td></tr>
            ))}
          </tbody>
        </table>
      </Bloc>
    </>
  );
}

/** Capacité servie, intensité et coûts de service. */
export function CapaciteServie({ r, ctx }: { r: Rapport; ctx: Contexte }) {
  const rap = r.rapport;
  const cap = rap.capacite;
  return (
    <>
      <Bloc titre="Capacité et coûts de service" note="Plafond : sièges que vous pouviez servir (1,2 × plan). Intensité : unités de calcul (UC) consommées par siège.">
        <table className="tableau">
          <thead><tr><th>Marque</th><th className="nombre">Plafond</th><th className="nombre">Sièges servis</th><th className="nombre">Intensité (UC/siège)</th>
            <th className="nombre">Coût unitaire</th><th className="nombre">Coût de service</th></tr></thead>
          <tbody>
            {Object.keys(cap.plafond).map((b) => (
              <tr key={b}><td>{ctx.nomMarque(b)}</td>
                <td className="nombre">{fmt.entier(cap.plafond[b])}</td>
                <td className="nombre">{fmt.entier(cap.sieges_servis[b])}</td>
                <td className="nombre">{fmt.decimal(cap.intensite[b])}</td>
                <td className="nombre">{fmt.prix(cap.cout_unitaire[b])}</td>
                <td className="nombre">{centimes(Object.values(cap.couts[b] ?? {}).reduce((s, x) => s + x, 0))}</td></tr>
            ))}
          </tbody>
        </table>
        {Object.entries(cap.parc).map(([f, lots]) => lots.length > 0 && (
          <p key={f} className="mt-2 text-sm text-slate-600">
            Parc GPU propre : {fmt.entier(lots.reduce((s, l) => s + l.capacite, 0))} UC/an, utilisé à {fmt.pourcent(cap.utilisation_parc[f])}.
          </p>
        ))}
      </Bloc>
    </>
  );
}

/** Effectifs commerciaux et mouvements. */
export function EffectifsCommerciaux({ r, ctx }: { r: Rapport; ctx: Contexte }) {
  const rap = r.rapport;
  return (
    <>
      <Bloc titre="Force commerciale">
        <table className="tableau">
          <thead><tr><th>Marque</th><th className="nombre">ETP Grands comptes</th><th className="nombre">ETP Intégrateurs</th></tr></thead>
          <tbody>
            {Object.entries(rap.force_commerciale.effectifs).map(([b, e]) => (
              <tr key={b}><td>{ctx.nomMarque(b)}</td><td className="nombre">{fmt.entier(e.grands_comptes)}</td><td className="nombre">{fmt.entier(e.integrateurs)}</td></tr>
            ))}
          </tbody>
        </table>
        {Object.entries(rap.force_commerciale.mouvements).map(([f, m]) => (
          <p key={f} className="mt-2 text-sm text-slate-600">Recrues : {fmt.entier(m.recrues)} · départs : {fmt.entier(m.departs)} · productivité : {fmt.pourcent(rap.force_commerciale.productivite[f])}</p>
        ))}
      </Bloc>
    </>
  );
}

export function Operations({ r, ctx }: { r: Rapport; ctx: Contexte }) {
  return (
    <div className="space-y-8">
      <DecisionsAppliquees r={r} ctx={ctx} />
      <VentesParCanal r={r} ctx={ctx} />
      <CapaciteServie r={r} ctx={ctx} />
      <EffectifsCommerciaux r={r} ctx={ctx} />
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// R&D
// ----------------------------------------------------------------------------------------
export function RD({ r, ctx }: { r: Rapport; ctx: Contexte }) {
  const rap = r.rapport;
  return (
    <div className="space-y-8">
      <Bloc titre="Projets">
        <table className="tableau">
          <thead><tr><th>Projet</th><th>Marché</th><th>Statut</th><th>Spécifications</th><th className="nombre">Intensité</th><th className="nombre">Dépense cumulée</th></tr></thead>
          <tbody>
            {rap.projets.map((p) => (
              <tr key={p.id}>
                <td>{p.nom} <span className="text-xs text-slate-400">{p.id}</span></td>
                <td>{ctx.nomMarche(p.marche).split(" ")[0]}</td>
                <td>{libelle(p.statut)}{p.periode_achevement != null && p.statut === "acheve" ? ` (P${p.periode_achevement})` : ""}</td>
                <td className="text-xs text-slate-600">{Object.entries(p.attributs).map(([k, x]) => `${ctx.nomAttribut(k)} ${fmt.decimal(x)}`).join(" · ")}</td>
                <td className="nombre">{fmt.decimal(p.intensite_base ?? p.intensite_visee)}</td>
                <td className="nombre">{centimes(p.depense)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Bloc>
      {Object.keys(rap.faisabilites).length > 0 && (
        <Bloc titre="Études de faisabilité" note="Résultat exact : budget encore nécessaire pour achever le projet et intensité de calcul minimale.">
          <table className="tableau">
            <thead><tr><th>Projet</th><th className="nombre">Budget requis</th><th className="nombre">Reste à investir</th><th className="nombre">Intensité minimale</th></tr></thead>
            <tbody>
              {Object.entries(rap.faisabilites).map(([id, f]) => (
                <tr key={id}><td>{id}</td><td className="nombre">{centimes(f.budget_requis as number)}</td>
                  <td className="nombre">{centimes(f.budget_restant as number)}</td><td className="nombre">{fmt.decimal(f.intensite_min as number)}</td></tr>
              ))}
            </tbody>
          </table>
        </Bloc>
      )}
      {Object.keys(rap.estimations).length > 0 && (
        <Bloc titre="Estimations immédiates" note="Approximatives et plutôt optimistes : le budget réellement nécessaire est souvent plus élevé.">
          <table className="tableau max-w-xl">
            <thead><tr><th>Projet</th><th className="nombre">Reste à investir (estimation)</th></tr></thead>
            <tbody>
              {Object.entries(rap.estimations).map(([id, x]) => <tr key={id}><td>{id}</td><td className="nombre">{centimes(x as unknown as number)}</td></tr>)}
            </tbody>
          </table>
        </Bloc>
      )}
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// Analyse : décomposition causale, écarts, journal de prévisions
// ----------------------------------------------------------------------------------------
const FACTEURS: [keyof NonNullable<Rapport["decomposition"]>["indicateurs"][string], string][] = [
  ["herite", "Héritage (élan des périodes passées)"],
  ["decisions", "Vos décisions de la période"],
  ["concurrents", "Décisions des concurrents"],
  ["environnement", "Environnement et événements"],
];
const EFFETS: Record<string, string> = {
  marche: "Taille du marché", part: "Part de marché", prix: "Prix", mix_canal: "Mix de canaux", cout_unitaire: "Coût unitaire", marketing: "Dépenses marketing",
};

export function Analyse({ r, ctx }: { r: Rapport; ctx: Contexte }) {
  const indicateurs = Object.entries(r.decomposition?.indicateurs ?? {});
  const [choix, setChoix] = useState(indicateurs.find(([k]) => k.startsWith("division"))?.[0] ?? indicateurs[0]?.[0]);
  const sel = indicateurs.find(([k]) => k === choix);
  const nomIndicateur = (k: string) => {
    const [objet, ind] = k.split(":");
    const noms: Record<string, string> = { sieges: "sièges vendus", part_valeur: "part de marché en valeur",
      contribution_apres_marketing: "contribution après marketing", contribution_nette: "contribution nette" };
    return `${objet === "division" ? "Division" : ctx.nomMarque(objet)} : ${noms[ind] ?? libelle(ind)}`;
  };
  const formatInd = (k: string) => (x: number) => k.endsWith("part_valeur") ? `${x >= 0 ? "+" : ""}${fmt.decimal(x)} pt` : k.endsWith("sieges") ? fmt.entier(x) : fmt.euros(x);
  return (
    <div className="space-y-8">
      {r.periode === 0 ? <p className="text-sm text-slate-500">L'analyse des variations commence avec les résultats de la période 1.</p> : <>
        {sel && (
          <Bloc titre="Pourquoi vos résultats ont-ils changé ?"
            note="Décomposition de la variation par rapport à la période précédente : la part due à l'élan passé, à vos décisions, à celles des concurrents et à l'environnement (rejeux de la simulation).">
            <select className="mb-3 rounded border border-slate-300 px-2 py-1 text-sm" value={choix} onChange={(e) => setChoix(e.target.value)}>
              {indicateurs.map(([k]) => <option key={k} value={k}>{nomIndicateur(k)}</option>)}
            </select>
            <p className="mb-3 text-sm text-slate-700">
              {formatInd(sel[0])(sel[1].avant).replace(/^\+/, "")} → <strong>{formatInd(sel[0])(sel[1].apres).replace(/^\+/, "")}</strong>
            </p>
            <Barres lignes={FACTEURS.map(([k, l]) => ({ libelle: l, valeur: sel[1][k] as number }))} format={formatInd(sel[0])} />
          </Bloc>
        )}
        {r.ecarts && (
          <Bloc titre="Analyse des écarts de contribution" note="Variation de la contribution après marketing de chaque marque, expliquée par effet.">
            <div className="grid gap-6 lg:grid-cols-2">
              {Object.entries(r.ecarts.par_marque).map(([b, e]) => (
                <div key={b} className="space-y-2">
                  <div className="text-sm font-semibold">{ctx.nomMarque(b)} : {fmt.euros(e.variation)}</div>
                  <Barres lignes={Object.entries(e.effets).map(([k, x]) => ({ libelle: EFFETS[k] ?? libelle(k), valeur: x }))} format={(x) => fmt.euros(x)} />
                </div>
              ))}
            </div>
          </Bloc>
        )}
      </>}
      {r.journal && (
        <Bloc titre="Vos prévisions face au réalisé"
          note={`Erreur moyenne : ${fmt.pourcent(r.journal.mape)} · biais : ${fmt.pourcent(r.journal.biais)} (positif = prévisions trop optimistes)${r.journal.couverture != null ? ` · réalisé dans vos intervalles : ${fmt.pourcent(r.journal.couverture)}` : ""}.`}>
          <table className="tableau">
            <thead><tr><th>Indicateur</th><th>Marque</th><th className="nombre">Prévu</th><th className="nombre">Réalisé</th><th className="nombre">Écart</th><th>Intervalle</th></tr></thead>
            <tbody>
              {r.journal.previsions.map((p, i) => {
                const f = p.indicateur.startsWith("part") ? fmt.pourcent : p.indicateur === "contribution_nette" ? fmt.euros : fmt.entier;
                return (
                  <tr key={i}><td>{libelle(p.indicateur)}</td><td>{p.marque ? ctx.nomMarque(p.marque) : "—"}</td>
                    <td className="nombre">{f(p.valeur)}</td><td className="nombre">{f(p.realise)}</td>
                    <td className="nombre">{fmt.pourcent(p.erreur_relative)}</td>
                    <td>{p.intervalle ? `${f(p.intervalle[0])} à ${f(p.intervalle[1])} ${p.dans_intervalle ? "✓" : "✗"}` : "—"}</td></tr>
                );
              })}
            </tbody>
          </table>
        </Bloc>
      )}
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// Tendances (toutes les périodes publiées)
// ----------------------------------------------------------------------------------------
export function Tendances({ rapports, ctx }: { rapports: Rapport[]; ctx: Contexte }) {
  const periodes = rapports.map((r) => r.periode);
  const marches = [...new Set(rapports.flatMap((r) => Object.entries(r.actualites.marches).filter(([, m]) => m.marques.length).map(([k]) => k)))];
  const [marche, setMarche] = useState(marches[0]);
  const parEntreprise = (val: (r: Rapport, f: string) => number | null): Serie[] => ctx.entreprises.map((f) => ({
    id: f, nom: ctx.nomEntreprise(f), couleur: couleurEntreprise(ctx.entreprises, f), epaisseur: f === ctx.entreprise ? 3 : 2,
    valeurs: rapports.map((r) => val(r, f)),
  }));
  const ent = (r: Rapport, f: string) => r.actualites.entreprises.find((e) => e.entreprise === f);
  const nosMarques = [...new Set(rapports.flatMap((r) => Object.values(r.actualites.marches).flatMap((m) => m.marques)
    .filter((b) => b.entreprise === ctx.entreprise).map((b) => b.marque)))];
  const marqueDe = (r: Rapport, b: string) => Object.values(r.actualites.marches).flatMap((m) => m.marques).find((x) => x.marque === b);
  const seriesMarques = (val: (x: NonNullable<ReturnType<typeof marqueDe>>) => number): Serie[] => nosMarques.map((b, i) => ({
    id: b, nom: ctx.nomMarque(b), couleur: COULEURS[i % 6],
    valeurs: rapports.map((r) => { const x = marqueDe(r, b); return x ? val(x) : null; }),
  }));
  if (rapports.length < 2) return <p className="text-sm text-slate-500">Les tendances apparaissent à partir de deux périodes publiées.</p>;
  return (
    <div className="grid gap-8 xl:grid-cols-2">
      <Bloc titre="Indice de performance par entreprise">
        <Courbes series={parEntreprise((r, f) => ent(r, f)?.indice ?? null)} periodes={periodes} format={(x) => fmt.decimal(x)} />
      </Bloc>
      <Bloc titre="Contribution nette par entreprise">
        <Courbes series={parEntreprise((r, f) => (r.periode === 0 ? null : ent(r, f)?.contribution_nette ?? null))} periodes={periodes} format={(x) => compact(x)} />
      </Bloc>
      <Bloc titre="Part de marché en valeur par entreprise">
        {marches.length > 1 && (
          <select className="mb-2 rounded border border-slate-300 px-2 py-1 text-sm" value={marche} onChange={(e) => setMarche(e.target.value)}>
            {marches.map((k) => <option key={k} value={k}>{ctx.nomMarche(k)}</option>)}
          </select>
        )}
        <Courbes periodes={periodes} format={(x) => fmt.pourcent(x)}
          series={parEntreprise((r, f) => {
            const m = r.actualites.marches[marche];
            return m && m.marques.length ? m.marques.filter((b) => b.entreprise === f).reduce((s, b) => s + b.part_valeur, 0) : null;
          })} />
      </Bloc>
      <Bloc titre="Vos marques : sièges vendus">
        <Courbes series={seriesMarques((x) => x.sieges)} periodes={periodes} format={(x) => compact(x, false)} />
      </Bloc>
      <Bloc titre="Vos marques : prix">
        <Courbes series={seriesMarques((x) => x.prix)} periodes={periodes} format={(x) => fmt.prix(x)} />
      </Bloc>
    </div>
  );
}

function compact(x: number | null, euros = true): string {
  if (x == null) return "—";
  const a = Math.abs(x);
  const t = a >= 1e9 ? `${fmt.decimal(x / 1e9)} Md` : a >= 1e6 ? `${fmt.decimal(x / 1e6)} M` : a >= 1e3 ? `${fmt.decimal(x / 1e3)} k` : fmt.decimal(x);
  return euros ? `${t} €` : t;
}
