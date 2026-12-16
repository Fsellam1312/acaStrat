import type { ReactNode } from "react";
import { fmt } from "../../format";
import { libelle, parMarche, UNITES, UTILITE_ETUDES } from "../libelles";
import { BoutonLien, Case, ChampNombre, Choix, Note, Texte, useEnErreur } from "./champs";
import type { Aide, JeuDecisions, Journal, Mix, Operation, Prevision, ProjetRD, Repartition } from "./types";

export type Maj = (f: (d: JeuDecisions) => void) => void;
type Props = { d: JeuDecisions; maj: Maj; aide: Aide };

// ----------------------------------------------------------------------------------------
// Marques de l'équipe (actives et lancées dans la période)
// ----------------------------------------------------------------------------------------
export type MarqueEquipe = { id: string; nom: string; marche: string; nouvelle: boolean; prix_precedent: number | null;
  prix_minimal: number | null; effectifs: Record<string, number> };

export function marquesEquipe(aide: Aide, d: JeuDecisions): MarqueEquipe[] {
  const actives = aide.marques.map((m) => ({ ...m, nouvelle: false }));
  const lancees = d.portefeuille.filter((o) => o.action === "lancer" && o.marche).map((o) => ({
    id: aide.prochaines_marques[o.marche!], nom: o.nom || "(nouvelle marque)", marche: o.marche!, nouvelle: true,
    prix_precedent: null, prix_minimal: null, effectifs: {},
  }));
  return [...actives, ...lancees];
}

const nomMarque = (marques: MarqueEquipe[], id: string) => marques.find((m) => m.id === id)?.nom ?? id;

function Total({ valeurs, chemin }: { valeurs: Repartition; chemin: string }) {
  const total = Object.values(valeurs).reduce((a, b) => a + (b ?? 0), 0);
  const ok = Math.abs(total - 1) <= 0.005 || total === 0;
  const enErreur = useEnErreur(chemin);
  return (
    <span className={`text-xs font-medium ${ok && !enErreur ? "text-slate-500" : "text-red-700"}`}>
      Total {fmt.pourcent(total)}{!ok && " (doit faire 100 %)"}
    </span>
  );
}

function RepartitionChamps({ cles, valeurs, onChange, chemin, desactive }: {
  cles: string[]; valeurs: Repartition; onChange: (r: Repartition) => void; chemin: string; desactive?: boolean;
}) {
  return (
    <div className="space-y-1.5">
      {cles.map((k) => (
        <div key={k} className="flex items-center justify-between gap-2">
          <span className="text-sm text-slate-700">{libelle(k)}</span>
          <ChampNombre valeur={valeurs[k] ?? 0} echelle={100} suffixe="%" largeur="w-24" chemin={`${chemin}.${k}`} desactive={desactive}
            onChange={(x) => {
              const r = { ...valeurs, [k]: x ?? 0 };
              onChange(Object.fromEntries(Object.entries(r).filter(([, v]) => v > 0)));
            }} />
        </div>
      ))}
      <div className="flex items-center justify-between pt-1">
        <Total valeurs={valeurs} chemin={chemin} />
        <BoutonLien desactive={desactive} onClick={() => onChange(Object.fromEntries(cles.map((k) => [k, Math.round(10000 / cles.length) / 10000])))}>
          Répartir également
        </BoutonLien>
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// Mix marketing, découpé par domaine : prix, communication, positionnement, plan de capacité
// ----------------------------------------------------------------------------------------
type MajMix = (f: (x: Mix) => void) => void;

/** Une carte par marque de l'équipe, avec son mix courant. */
function ParMarque({ d, maj, aide, rendu }: Props & { rendu: (m: MarqueEquipe, mix: Mix, majMix: MajMix, libre: boolean) => ReactNode }) {
  const marques = marquesEquipe(aide, d);
  const modifiees = new Set(d.portefeuille.filter((o) => o.action === "modifier").map((o) => o.marque));
  if (!marques.length) return <Note>Aucune marque pour l'instant : lancez-en une dans la section Produits.</Note>;
  return (
    <div className="space-y-4">
      {marques.map((m) => {
        const mix = d.mix[m.id];
        if (!mix) return null;
        return (
          <section key={m.id} className="rounded-lg border border-slate-200 p-4">
            <h3 className="mb-3 font-semibold">
              {m.nom} <span className="text-sm font-normal text-slate-400">{m.id} · {aide.regles.marches[m.marche]?.nom}</span>
              {m.nouvelle && <span className="ml-2 rounded bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800">lancement</span>}
            </h3>
            {rendu(m, mix, (f) => maj((x) => f(x.mix[m.id])), m.nouvelle || modifiees.has(m.id))}
          </section>
        );
      })}
    </div>
  );
}

export function DecisionsPrix(props: Props) {
  const { aide } = props;
  return (
    <div className="space-y-4">
      <Note>
        Prix public annuel par siège. Il ne peut varier que de ±{fmt.pourcent(aide.variation_max)} par rapport à la période précédente,
        sauf l'année d'un lancement ou d'une modification de la marque. Le prix minimal évite la vente à perte (anti-dumping).
      </Note>
      <ParMarque {...props} rendu={(m, mix, majMix, libre) => {
        const bornes = m.prix_precedent != null && !libre
          ? [m.prix_precedent * (1 - aide.variation_max), m.prix_precedent * (1 + aide.variation_max)] : null;
        return (
          <div className="flex flex-wrap items-end gap-6">
            <div>
              <span className="etiquette">Prix annuel par siège</span>
              <ChampNombre valeur={mix.prix} suffixe="€" chemin={`mix.${m.id}.prix`} onChange={(x) => majMix((v) => { v.prix = x; })} />
            </div>
            <Note>
              {m.prix_precedent != null && <>Précédent : {fmt.prix(m.prix_precedent)}. </>}
              {bornes && <>Autorisé : {fmt.prix(bornes[0])} à {fmt.prix(bornes[1])}. </>}
              {m.prix_minimal != null && <>Minimum : {fmt.prix(m.prix_minimal)}.</>}
            </Note>
          </div>
        );
      }} />
    </div>
  );
}

export function DecisionsPlanCapacite(props: Props) {
  return (
    <div className="space-y-4">
      <Note>Plan de capacité : les sièges que vous prévoyez de servir. Vous servirez jusqu'à 1,2 fois ce plan ; au-delà, les ventes sont perdues.</Note>
      <ParMarque {...props} rendu={(m, mix, majMix) => (
        <div>
          <span className="etiquette">Plan de capacité</span>
          <ChampNombre valeur={mix.plan_capacite} entier suffixe="sièges" largeur="w-44" chemin={`mix.${m.id}.plan_capacite`}
            onChange={(x) => majMix((v) => { v.plan_capacite = x ?? 0; })} />
        </div>
      )} />
    </div>
  );
}

export function DecisionsPub(props: Props) {
  const { aide } = props;
  return (
    <ParMarque {...props} rendu={(m, mix, majMix) => {
      const c = `mix.${m.id}`;
      const regles = aide.regles.marches[m.marche];
      const pubNulle = !mix.pub.budget;
      return (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-3">
            <div>
              <span className="etiquette">Budget publicitaire</span>
              <ChampNombre valeur={mix.pub.budget} suffixe="€" largeur="w-40" chemin={`${c}.pub.budget`}
                onChange={(x) => majMix((v) => { v.pub.budget = x ?? 0; })} />
            </div>
            <div>
              <span className="etiquette">Part consacrée à la recherche publicitaire</span>
              <ChampNombre valeur={mix.pub.part_recherche} echelle={100} suffixe="%" largeur="w-24" chemin={`${c}.pub.part_recherche`}
                desactive={pubNulle} onChange={(x) => majMix((v) => { v.pub.part_recherche = x ?? 0; })} />
              <Note>Au plus {fmt.pourcent(aide.regles.part_recherche_max)}. Améliore l'efficacité des messages.</Note>
            </div>
          </div>
          <div>
            <span className="etiquette">Segments ciblés par la publicité</span>
            <RepartitionChamps cles={regles.segments} valeurs={mix.pub.segments} chemin={`${c}.pub.segments`} desactive={pubNulle}
              onChange={(r) => majMix((v) => { v.pub.segments = r; })} />
          </div>
          <div>
            <span className="etiquette">Répartition entre médias</span>
            <RepartitionChamps cles={aide.regles.categories_media} valeurs={mix.pub.medias} chemin={`${c}.pub.medias`} desactive={pubNulle}
              onChange={(r) => majMix((v) => { v.pub.medias = r; })} />
          </div>
        </div>
      );
    }} />
  );
}

export function DecisionsPositionnement(props: Props) {
  const { aide } = props;
  return (
    <div className="space-y-4">
      <Note>
        Objectifs perceptuels de la publicité (facultatif, {aide.regles.max_dimensions_objectif} au plus par marque) : la publicité déplace
        progressivement la perception de la marque vers la cible, dans la limite de ce que le produit rend crédible. Sans budget publicitaire,
        ils n'ont pas d'effet (section Communication).
      </Note>
      <ParMarque {...props} rendu={(m, mix, majMix) => {
        const c = `mix.${m.id}`;
        const regles = aide.regles.marches[m.marche];
        const dimensions: [string, string][] = [
          ...Object.entries(regles.attributs).map(([k, a]): [string, string] => [k, `${a.nom} (échelle 1 à 7)`]),
          ...regles.axes_carte.map((k): [string, string] => [k, `Axe ${libelle(k)} (−10 à +10)`]),
        ];
        return (
          <div className="space-y-2">
            {mix.objectifs_perceptuels.length === 0 && <Note>Aucun objectif : la publicité entretient la perception actuelle.</Note>}
            {mix.objectifs_perceptuels.map((o, i) => (
              <div key={i} className="flex flex-wrap items-center gap-2">
                <Choix valeur={o.dimension} options={dimensions} largeur="w-72" chemin={`${c}.objectifs_perceptuels[${i}].dimension`}
                  onChange={(v) => majMix((x) => { x.objectifs_perceptuels[i].dimension = v; })} />
                <span className="text-sm text-slate-600">cible</span>
                <ChampNombre valeur={o.cible} largeur="w-24" chemin={`${c}.objectifs_perceptuels[${i}].cible`}
                  onChange={(v) => majMix((x) => { x.objectifs_perceptuels[i].cible = v ?? 0; })} />
                <BoutonLien onClick={() => majMix((x) => { x.objectifs_perceptuels.splice(i, 1); })}>Retirer</BoutonLien>
              </div>
            ))}
            {mix.objectifs_perceptuels.length < aide.regles.max_dimensions_objectif && (
              <BoutonLien onClick={() => majMix((x) => {
                const libres = dimensions.map(([k]) => k).filter((k) => !x.objectifs_perceptuels.some((o) => o.dimension === k));
                const k = libres[0];
                x.objectifs_perceptuels.push({ dimension: k, cible: k in regles.attributs ? 4 : 0 });
              })}>+ Ajouter un objectif</BoutonLien>
            )}
          </div>
        );
      }} />
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// Force commerciale
// ----------------------------------------------------------------------------------------
export function OngletForce({ d, maj, aide }: Props) {
  const marques = marquesEquipe(aide, d);
  return (
    <div className="space-y-4">
      <Note>
        Effectifs commerciaux (équivalents temps plein) par marque sur les canaux Grands comptes et Intégrateurs, et budgets des canaux
        Magasins d'applications et Direct. Recruter ou réduire les effectifs a un coût ; les nouveaux commerciaux montent en puissance
        progressivement. La force commerciale n'est jamais coupée en cas de dépassement de budget.
      </Note>
      <div className="overflow-x-auto">
        <table className="tableau">
          <thead>
            <tr><th>Marque</th><th>ETP Grands comptes</th><th>ETP Intégrateurs</th><th>Budget magasins d'applications</th><th>Budget canal direct</th></tr>
          </thead>
          <tbody>
            {marques.map((m) => {
              const fc = d.force_commerciale[m.id];
              if (!fc) return null;
              const c = `force_commerciale.${m.id}`;
              const majFc = (f: (x: typeof fc) => void) => maj((x) => f(x.force_commerciale[m.id]));
              return (
                <tr key={m.id}>
                  <td>{m.nom} <span className="text-xs text-slate-400">{m.id}</span></td>
                  <td>
                    <ChampNombre valeur={fc.etp_grands_comptes} entier largeur="w-24" chemin={`${c}.etp_grands_comptes`}
                      onChange={(x) => majFc((v) => { v.etp_grands_comptes = x ?? 0; })} />
                    <Note>actuel : {fmt.entier(m.effectifs.grands_comptes ?? 0)}</Note>
                  </td>
                  <td>
                    <ChampNombre valeur={fc.etp_integrateurs} entier largeur="w-24" chemin={`${c}.etp_integrateurs`}
                      onChange={(x) => majFc((v) => { v.etp_integrateurs = x ?? 0; })} />
                    <Note>actuel : {fmt.entier(m.effectifs.integrateurs ?? 0)}</Note>
                  </td>
                  <td><ChampNombre valeur={fc.budget_app} suffixe="€" largeur="w-36" chemin={`${c}.budget_app`}
                    onChange={(x) => majFc((v) => { v.budget_app = x ?? 0; })} /></td>
                  <td><ChampNombre valeur={fc.budget_direct} suffixe="€" largeur="w-36" chemin={`${c}.budget_direct`}
                    onChange={(x) => majFc((v) => { v.budget_direct = x ?? 0; })} /></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// Capacité
// ----------------------------------------------------------------------------------------
export function OngletCapacite({ d, maj, aide }: Props) {
  const marques = marquesEquipe(aide, d);
  const priorite = d.capacite.priorite;
  const autres = marques.filter((m) => !priorite.includes(m.id));
  const deplacer = (i: number, j: number) => maj((x) => {
    const p = x.capacite.priorite;
    [p[i], p[j]] = [p[j], p[i]];
  });
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <div className="space-y-2">
        <span className="etiquette">Achat de parc GPU propre</span>
        <ChampNombre valeur={d.capacite.achat_parc_uc} suffixe="UC / an" largeur="w-48" chemin="capacite.achat_parc_uc"
          onChange={(x) => maj((v) => { v.capacite.achat_parc_uc = x ?? 0; })} />
        <Note>
          UC : unités de calcul. Le parc acheté est livré l'année suivante et amorti sur 3 ans ; à pleine utilisation il revient moins cher
          que le cloud réservé, mais une nouvelle génération de GPU peut le rendre obsolète. L'achat est financé hors budget marketing,
          dans la limite du plafond d'investissement. Il n'est jamais reconduit d'une période à l'autre.
        </Note>
      </div>
      <div className="space-y-2">
        <span className="etiquette">Ordre de service en cas de capacité insuffisante</span>
        <ol className="space-y-1">
          {priorite.map((id, i) => (
            <li key={id} className="flex items-center gap-3 text-sm">
              <span className="w-5 text-slate-400">{i + 1}.</span>
              <span className="flex-1">{nomMarque(marques, id)}</span>
              <BoutonLien desactive={i === 0} onClick={() => deplacer(i, i - 1)}>monter</BoutonLien>
              <BoutonLien desactive={i === priorite.length - 1} onClick={() => deplacer(i, i + 1)}>descendre</BoutonLien>
              <BoutonLien onClick={() => maj((x) => { x.capacite.priorite.splice(i, 1); })}>retirer</BoutonLien>
            </li>
          ))}
        </ol>
        {autres.length > 0 && (
          <div className="flex flex-wrap gap-3 pt-1">
            {autres.map((m) => (
              <BoutonLien key={m.id} onClick={() => maj((x) => { x.capacite.priorite.push(m.id); })}>+ {m.nom}</BoutonLien>
            ))}
          </div>
        )}
        <Note>Sans ordre indiqué, la capacité disponible est partagée au prorata des plans.</Note>
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// R&D
// ----------------------------------------------------------------------------------------
export function OngletRD({ d, maj, aide }: Props) {
  const index = (projet: string) => d.rd.findIndex((p) => p.projet === projet);
  const estime = (projet: string) => d.estimations_immediates.includes(projet);
  const basculerEstimation = (projet: string, oui: boolean) => maj((x) => {
    x.estimations_immediates = x.estimations_immediates.filter((p) => p !== projet);
    if (oui) x.estimations_immediates.push(projet);
  });
  const majEnCours = (projet: string, f: (p: ProjetRD) => void) => maj((x) => {
    let p = x.rd.find((q) => q.projet === projet);
    if (!p) { p = { projet, budget: 0 }; x.rd.push(p); }
    f(p);
    if (!p.budget && !p.faisabilite && !p.abandon) x.rd = x.rd.filter((q) => q !== p);
  });
  const nouveaux = d.rd.map((p, i) => [p, i] as const).filter(([p]) => p.nouveau);
  const actifs = aide.projets_en_cours.length + nouveaux.length;
  const ajouter = (marche: string) => maj((x) => {
    const pris = new Set(x.rd.map((p) => p.projet));
    const id = aide.prochains_projets[marche].find((p) => !pris.has(p));
    if (!id) return;
    const attributs = aide.regles.marches[marche].attributs;
    x.rd.push({ projet: id, nouveau: true, nom: "", marche, intensite_visee: "minimale", budget: 0, faisabilite: false,
      x: Object.fromEntries(Object.entries(attributs).map(([k, a]) => [k, Math.round((a.plage[0] + a.plage[1]) / 2)])) });
  });
  return (
    <div className="space-y-6">
      <Note>
        Un projet développe une nouvelle version de produit. Il s'achève quand le budget cumulé atteint le budget requis (inconnu : une étude
        de faisabilité, à {fmt.euros(aide.regles.cout_faisabilite)}, le donne exactement à la période suivante ; l'estimation immédiate, gratuite,
        est approximative et optimiste). Un projet achevé permet de lancer ou de modifier une marque (section Produits).
        Au plus {aide.regles.max_projets_actifs} projets actifs et {aide.regles.max_estimations} estimations par période.
      </Note>
      <section>
        <h3 className="titre-carte">Projets en cours</h3>
        {aide.projets_en_cours.length === 0 ? <Note>Aucun projet en cours.</Note> : (
          <div className="overflow-x-auto">
            <table className="tableau">
              <thead><tr><th>Projet</th><th>Spécifications</th><th className="nombre">Déjà investi</th><th>Budget de la période</th>
                <th>Faisabilité</th><th>Abandon</th><th>Estimation</th></tr></thead>
              <tbody>
                {aide.projets_en_cours.map((p) => {
                  const r = d.rd[index(p.id)];
                  const c = `rd[${index(p.id)}]`;
                  return (
                    <tr key={p.id}>
                      <td>{p.nom} <span className="text-xs text-slate-400">{p.id} · {aide.regles.marches[p.marche]?.nom.split(" ")[0]}</span></td>
                      <td className="text-xs text-slate-600">{Object.entries(p.attributs).map(([k, v]) => `${aide.regles.marches[p.marche]?.attributs[k]?.nom ?? k} ${fmt.decimal(v)}`).join(" · ")}</td>
                      <td className="nombre">{fmt.euros(p.depense)}</td>
                      <td><ChampNombre valeur={r?.budget ?? 0} suffixe="€" largeur="w-36" chemin={`${c}.budget`}
                        onChange={(x) => majEnCours(p.id, (q) => { q.budget = x ?? 0; })} /></td>
                      <td><Case valeur={!!r?.faisabilite} chemin={`${c}.faisabilite`} onChange={(b) => majEnCours(p.id, (q) => { q.faisabilite = b; })} /></td>
                      <td><Case valeur={!!r?.abandon} chemin={`${c}.abandon`} onChange={(b) => majEnCours(p.id, (q) => { q.abandon = b; })} /></td>
                      <td><Case valeur={estime(p.id)} onChange={(b) => basculerEstimation(p.id, b)} /></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <section className="space-y-3">
        <h3 className="titre-carte">Nouveaux projets</h3>
        {nouveaux.map(([p, i]) => {
          const marche = aide.regles.marches[p.marche!];
          const c = `rd[${i}]`;
          const majP = (f: (q: ProjetRD) => void) => maj((x) => f(x.rd[i]));
          const minimale = p.intensite_visee === "minimale" || p.intensite_visee == null;
          return (
            <div key={p.projet} className="rounded-lg border border-slate-200 p-4">
              <div className="mb-3 flex flex-wrap items-center gap-3">
                <span className="text-sm font-semibold">{p.projet}</span>
                <span className="text-sm text-slate-500">{marche.nom}</span>
                <Texte valeur={p.nom ?? ""} placeholder="Nom du projet" chemin={`${c}.nom`} onChange={(v) => majP((q) => { q.nom = v; })} />
                <span className="flex-1" />
                <BoutonLien onClick={() => maj((x) => {
                  x.rd.splice(i, 1);
                  x.estimations_immediates = x.estimations_immediates.filter((e) => e !== p.projet);
                })}>Supprimer</BoutonLien>
              </div>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
                {Object.entries(marche.attributs).map(([k, a]) => (
                  <div key={k}>
                    <span className="etiquette !text-xs">{a.nom}</span>
                    <ChampNombre valeur={p.x?.[k] ?? null} largeur="w-full" chemin={`${c}.x.${k}`} suffixe={UNITES[a.unite ?? ""] || undefined}
                      onChange={(v) => majP((q) => { q.x = { ...q.x, [k]: v }; })} />
                    <Note>{fmt.decimal(a.plage[0])} à {fmt.decimal(a.plage[1])}</Note>
                  </div>
                ))}
              </div>
              <div className="mt-3 flex flex-wrap items-end gap-6">
                <div>
                  <span className="etiquette !text-xs">Intensité de calcul visée</span>
                  <div className="flex items-center gap-2">
                    <Case valeur={minimale} libelle="minimale" onChange={(b) => majP((q) => { q.intensite_visee = b ? "minimale" : 1; })} />
                    {!minimale && <ChampNombre valeur={p.intensite_visee as number} largeur="w-24" chemin={`${c}.intensite_visee`}
                      suffixe="UC / siège" onChange={(v) => majP((q) => { q.intensite_visee = v ?? 1; })} />}
                  </div>
                </div>
                <div>
                  <span className="etiquette !text-xs">Budget de la période</span>
                  <ChampNombre valeur={p.budget} suffixe="€" largeur="w-36" chemin={`${c}.budget`} onChange={(v) => majP((q) => { q.budget = v ?? 0; })} />
                </div>
                <Case valeur={!!p.faisabilite} libelle="Étude de faisabilité" chemin={`${c}.faisabilite`} onChange={(b) => majP((q) => { q.faisabilite = b; })} />
                <Case valeur={estime(p.projet)} libelle="Estimation immédiate" onChange={(b) => basculerEstimation(p.projet, b)} />
              </div>
            </div>
          );
        })}
        <div className="flex flex-wrap gap-4">
          {parMarche(aide.regles.marches).map(([k, m]) => (
            <BoutonLien key={k} desactive={actifs >= aide.regles.max_projets_actifs} onClick={() => ajouter(k)}>
              + Nouveau projet {m.nom.split(" ")[0]}
            </BoutonLien>
          ))}
        </div>
      </section>
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// Portefeuille
// ----------------------------------------------------------------------------------------
export function OngletPortefeuille({ d, maj, aide }: Props) {
  const marques = marquesEquipe(aide, d);
  const achevesDe = (marche: string) => aide.projets_acheves.filter((p) => p.marche === marche);
  const retirerOperation = (i: number) => maj((x) => {
    const op = x.portefeuille[i];
    x.portefeuille.splice(i, 1);
    if (op.action === "lancer" && op.marche) {
      const id = aide.prochaines_marques[op.marche];
      delete x.mix[id];
      delete x.force_commerciale[id];
      x.capacite.priorite = x.capacite.priorite.filter((p) => p !== id);
      x.initiatives = x.initiatives.filter((p) => p.marque !== id);
    }
  });
  const lancer = (marche: string) => maj((x) => {
    const id = aide.prochaines_marques[marche];
    const projet = achevesDe(marche)[0]?.id ?? "";
    x.portefeuille.push({ action: "lancer", nom: "", marche, projet });
    x.mix[id] = {
      prix: null, plan_capacite: 0, objectifs_perceptuels: [],
      pub: { budget: 0, part_recherche: 0, segments: {}, medias: {} },
    };
    x.force_commerciale[id] = { etp_grands_comptes: 0, etp_integrateurs: 0, budget_app: 0, budget_direct: 0 };
  });
  const dejaLancee = (marche: string) => d.portefeuille.some((o) => o.action === "lancer" && o.marche === marche);
  const libelleOp: Record<Operation["action"], string> = { lancer: "Lancer", modifier: "Modifier", retirer: "Retirer", maintenir: "Maintenir" };
  return (
    <div className="space-y-6">
      <Note>
        Lancer une nouvelle marque ou modifier une marque existante demande un projet R&D achevé sur le même marché. La marque lancée apparaît
        ensuite dans les sections Prix, Communication, Force de vente et Capacité : fixez son prix, sa publicité et son plan de capacité. Retirer une marque a un coût.
      </Note>
      <section>
        <h3 className="titre-carte">Projets achevés disponibles</h3>
        {aide.projets_acheves.length === 0 ? <Note>Aucun projet achevé pour l'instant.</Note> : (
          <ul className="space-y-1 text-sm">
            {aide.projets_acheves.map((p) => (
              <li key={p.id}><span className="font-medium">{p.nom}</span> <span className="text-slate-400">{p.id} · {aide.regles.marches[p.marche]?.nom}</span>
                <span className="ml-2 text-xs text-slate-500">{Object.entries(p.attributs).map(([k, v]) => `${aide.regles.marches[p.marche]?.attributs[k]?.nom ?? k} ${fmt.decimal(v)}`).join(" · ")}</span></li>
            ))}
          </ul>
        )}
      </section>
      <section className="space-y-3">
        <h3 className="titre-carte">Opérations de la période</h3>
        {d.portefeuille.length === 0 && <Note>Aucune opération : toutes les marques sont maintenues telles quelles.</Note>}
        {d.portefeuille.map((op, i) => {
          const c = `portefeuille[${i}]`;
          const majOp = (f: (o: Operation) => void) => maj((x) => f(x.portefeuille[i]));
          const marcheOp = op.action === "lancer" ? op.marche! : aide.marques.find((m) => m.id === op.marque)?.marche ?? "";
          return (
            <div key={i} className="flex flex-wrap items-center gap-3 rounded-lg border border-slate-200 p-3">
              <span className="w-20 text-sm font-semibold">{libelleOp[op.action]}</span>
              {op.action === "lancer" ? (
                <>
                  <span className="text-sm text-slate-500">{aide.regles.marches[op.marche!]?.nom.split(" ")[0]} · {aide.prochaines_marques[op.marche!]}</span>
                  <Texte valeur={op.nom ?? ""} placeholder="Nom de la nouvelle marque" chemin={`${c}.nom`} onChange={(v) => majOp((o) => { o.nom = v; })} />
                </>
              ) : (
                <Choix valeur={op.marque ?? ""} vide="Marque…" chemin={`${c}.marque`}
                  options={aide.marques.map((m) => [m.id, `${m.nom} (${m.id})`])}
                  onChange={(v) => majOp((o) => { o.marque = v; })} />
              )}
              {(op.action === "lancer" || op.action === "modifier") && (
                <>
                  <span className="text-sm text-slate-600">avec le projet</span>
                  <Choix valeur={op.projet ?? ""} vide="Projet achevé…" chemin={`${c}.projet`}
                    options={achevesDe(marcheOp).map((p) => [p.id, `${p.nom} (${p.id})`])}
                    onChange={(v) => majOp((o) => { o.projet = v; })} />
                </>
              )}
              <span className="flex-1" />
              <BoutonLien onClick={() => retirerOperation(i)}>Annuler</BoutonLien>
            </div>
          );
        })}
        <div className="flex flex-wrap gap-4">
          {parMarche(aide.regles.marches).map(([k, m]) => (
            <BoutonLien key={k} desactive={dejaLancee(k) || achevesDe(k).length === 0} onClick={() => lancer(k)}>
              + Lancer une marque {m.nom.split(" ")[0]}
            </BoutonLien>
          ))}
          <BoutonLien desactive={aide.projets_acheves.length === 0} onClick={() => maj((x) => { x.portefeuille.push({ action: "modifier", marque: "", projet: "" }); })}>
            + Modifier une marque
          </BoutonLien>
          <BoutonLien onClick={() => maj((x) => { x.portefeuille.push({ action: "retirer", marque: "" }); })}>+ Retirer une marque</BoutonLien>
        </div>
        {marques.some((m) => m.nouvelle) && <Note>Une seule marque peut être lancée par marché et par période.</Note>}
      </section>
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// Études
// ----------------------------------------------------------------------------------------
export function OngletEtudes({ d, maj, aide }: Props) {
  const commande = (type: string, marche: string) => d.etudes.find((e) => e.type === type && e.marche === marche);
  const basculer = (type: string, marche: string, oui: boolean, renforce = false) => maj((x) => {
    x.etudes = x.etudes.filter((e) => !(e.type === type && e.marche === marche));
    if (oui) x.etudes.push({ type, marche, renforce });
  });
  const total = d.etudes.reduce((s, e) => {
    const p = aide.etudes.find((x) => x.type === e.type && x.marche === e.marche)?.prix ?? 0;
    return s + p * (e.renforce ? aide.facteur_renforce : 1);
  }, 0);
  return (
    <div className="space-y-5">
      <Note>
        Les études sont livrées avec les résultats de la période. Elles sont estimées sur un échantillon : leurs chiffres comportent une marge
        d'erreur. L'échantillon renforcé la réduit (coût × {fmt.decimal(aide.facteur_renforce)}). Total commandé : <strong>{fmt.euros(total)}</strong>.
      </Note>
      {parMarche(aide.regles.marches).map(([k, m]) => (
        <section key={k}>
          <h3 className="titre-carte">{m.nom}</h3>
          <table className="tableau">
            <thead><tr><th>Étude</th><th className="nombre">Prix</th><th>Commander</th><th>Échantillon renforcé</th></tr></thead>
            <tbody>
              {aide.etudes.filter((e) => e.marche === k).map((e) => {
                const c = commande(e.type, k);
                const i = d.etudes.findIndex((x) => x.type === e.type && x.marche === k);
                return (
                  <tr key={e.type} className={c ? "bg-accent-50" : ""}>
                    <td>
                      {e.nom} <span className="text-xs text-slate-400">{e.type}</span>
                      {UTILITE_ETUDES[e.type] && <div className="text-xs text-slate-500">{UTILITE_ETUDES[e.type]}</div>}
                    </td>
                    <td className="nombre">{fmt.euros(e.prix)}</td>
                    <td><Case valeur={!!c} chemin={i >= 0 ? `etudes[${i}]` : undefined} onChange={(b) => basculer(e.type, k, b)} /></td>
                    <td>{e.renforcable && <Case valeur={!!c?.renforce} desactive={!c} chemin={i >= 0 ? `etudes[${i}].renforce` : undefined}
                      onChange={(b) => basculer(e.type, k, true, b)} />}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </section>
      ))}
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// Initiatives
// ----------------------------------------------------------------------------------------
export function OngletInitiatives({ d, maj, aide }: Props) {
  const marques = marquesEquipe(aide, d);
  const max = aide.regles.max_initiatives;
  return (
    <div className="space-y-4">
      <Note>Actions ponctuelles rattachées à une marque ({max} au plus par période). Coûts indexés de la période :</Note>
      <ul className="grid gap-1 text-sm sm:grid-cols-2">
        {aide.initiatives.map((i) => <li key={i.type}><span className="font-medium">{libelle(i.type)}</span> : {i.cout}</li>)}
      </ul>
      <div className="space-y-2">
        {d.initiatives.map((ini, i) => (
          <div key={i} className="flex flex-wrap items-center gap-3">
            <Choix valeur={ini.type} chemin={`initiatives[${i}].type`} largeur="w-64"
              options={aide.initiatives.map((x) => [x.type, libelle(x.type)])} onChange={(v) => maj((x) => { x.initiatives[i].type = v; })} />
            <span className="text-sm text-slate-600">pour</span>
            <Choix valeur={ini.marque} chemin={`initiatives[${i}].marque`} options={marques.map((m) => [m.id, m.nom])}
              onChange={(v) => maj((x) => { x.initiatives[i].marque = v; })} />
            <BoutonLien onClick={() => maj((x) => { x.initiatives.splice(i, 1); })}>Retirer</BoutonLien>
          </div>
        ))}
        {d.initiatives.length < max && (
          <BoutonLien onClick={() => maj((x) => { x.initiatives.push({ type: aide.initiatives[0].type, marque: marques[0]?.id ?? "" }); })}>
            + Ajouter une initiative
          </BoutonLien>
        )}
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------------------------
// Journal de prévisions
// ----------------------------------------------------------------------------------------
const INDICATEURS = ["ventes", "part_valeur", "part_volume", "contribution_nette"];

export function OngletJournal({ journal, setJournal, marques }: {
  journal: Journal; setJournal: (j: Journal) => void; marques: MarqueEquipe[];
}) {
  const previsions = journal?.previsions ?? [];
  const majP = (i: number, f: (p: Prevision) => void) => {
    const copie = structuredClone(previsions);
    f(copie[i]);
    setJournal({ previsions: copie });
  };
  return (
    <div className="space-y-4">
      <Note>
        Facultatif : notez vos prévisions pour cette période. Elles seront comparées au réalisé dans votre rapport, ce qui vous aide à
        comprendre ce qui a marché ou non. L'intervalle (borne basse, borne haute) mesure votre confiance.
      </Note>
      <table className="tableau">
        <thead><tr><th>Indicateur</th><th>Marque</th><th>Valeur prévue</th><th>Borne basse</th><th>Borne haute</th><th></th></tr></thead>
        <tbody>
          {previsions.map((p, i) => {
            const part = p.indicateur.startsWith("part");
            const ech = part ? 100 : 1;
            const suf = part ? "%" : p.indicateur === "contribution_nette" ? "€" : "sièges";
            return (
              <tr key={i}>
                <td><Choix valeur={p.indicateur} largeur="w-56" options={INDICATEURS.map((k) => [k, libelle(k)])}
                  onChange={(v) => majP(i, (q) => { q.indicateur = v; if (v === "contribution_nette") delete q.marque; else q.marque ??= marques[0]?.id; })} /></td>
                <td>{p.indicateur !== "contribution_nette" && <Choix valeur={p.marque ?? ""} largeur="w-40"
                  options={marques.map((m) => [m.id, m.nom])} onChange={(v) => majP(i, (q) => { q.marque = v; })} />}</td>
                <td><ChampNombre valeur={p.valeur} echelle={ech} suffixe={suf} largeur="w-36" onChange={(v) => majP(i, (q) => { q.valeur = v; })} /></td>
                <td><ChampNombre valeur={p.intervalle?.[0] ?? null} echelle={ech} largeur="w-28"
                  onChange={(v) => majP(i, (q) => { q.intervalle = v == null ? undefined : [v, q.intervalle?.[1] ?? v]; })} /></td>
                <td><ChampNombre valeur={p.intervalle?.[1] ?? null} echelle={ech} largeur="w-28"
                  onChange={(v) => majP(i, (q) => { q.intervalle = v == null ? undefined : [q.intervalle?.[0] ?? v, v]; })} /></td>
                <td><BoutonLien onClick={() => setJournal({ previsions: previsions.filter((_, j) => j !== i) })}>Retirer</BoutonLien></td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <BoutonLien onClick={() => setJournal({ previsions: [...previsions, { indicateur: "ventes", marque: marques[0]?.id, valeur: null }] })}>
        + Ajouter une prévision
      </BoutonLien>
    </div>
  );
}
