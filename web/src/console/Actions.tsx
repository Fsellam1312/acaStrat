// Événements et prêts de la période ouverte. Les formulaires sont construits à partir du catalogue du moteur
// (bornes, valeurs par défaut, préavis) ; chaque action est contrôlée par le moteur avant d'être enregistrée.

import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { Chargement, Message } from "../commun";
import { libelle } from "../equipe/libelles";
import { fmt } from "../format";

type Champ = {
  cle: string;
  type: "choix" | "choix_marche" | "nombre" | "entier" | "segments" | "multi" | "multi_marche" | "liste_nombres";
  options?: string[] | Record<string, string[]>;
  defaut?: unknown;
  min?: number;
  max?: number;
  longueur_max?: number;
  plage_attribut?: Record<string, Record<string, [number, number]>>;
  si?: Record<string, string>;
};
type Evenement = { code: string; libelle: string; description: string; preavis_min: number; preavis_defaut: number; champs: Champ[] };
type Catalogue = { evenements: Evenement[]; pret: { entreprises: string[]; taux_defaut: number; duree_defaut: number } };
type Ligne = { rang: number; action: Record<string, unknown>; ok: boolean; erreur: string | null; resultat: Record<string, unknown> | null };
type Actions = { periode: number; modifiable: boolean; actions: Ligne[] };
type Valeurs = Record<string, unknown>;

const NOMS_CHAMPS: Record<string, string> = {
  marche: "Marché", attribut: "Attribut réglementé", seuil: "Seuil minimal", segments: "Segments concernés", sanction: "Sanction",
  taux: "Taux de l'amende (part du CA du périmètre)", saut: "Ampleur", croissances: "Croissance du PIB par période",
  attributs: "Attributs touchés", saut_ideal: "Hausse de l'idéal (points 1–7)", hausse_importance: "Hausse de l'importance",
  categorie: "Catégorie de coûts", variation: "Variation", hausse_max: "Hausse de prix maximale", duree: "Durée (périodes)",
  marches: "Marchés", hausse: "Hausse de l'éveil", periode_effet: "Période d'effet",
};
const CHOIX: Record<string, string> = {
  dialoq: "Dialoq", codeq: "Codeq", exclusion: "Exclusion du périmètre", amende: "Amende", medias: "Achat d'espace publicitaire",
  commerciaux: "Coûts commerciaux", securite: "Sécurité", conformite: "Conformité", prudence: "Prudence",
};
const nomChoix = (x: string) => CHOIX[x] ?? libelle(x);
const FRACTIONS = new Set(["taux", "saut", "variation", "hausse_max", "hausse_importance"]);

function valeursParDefaut(ev: Evenement, periode: number): Valeurs {
  const v: Valeurs = { periode_effet: periode + ev.preavis_defaut };
  for (const c of ev.champs) {
    if (c.defaut !== undefined) v[c.cle] = c.defaut;
  }
  for (const c of ev.champs) {
    const p = plageAttribut(ev, c, v);
    if (p && v[c.cle] === undefined) v[c.cle] = Math.round((p[0] + p[1]) / 2);
  }
  return v;
}

/** Plage de l'attribut visé ; « par défaut », le moteur prend le premier attribut réglementable du marché. */
function plageAttribut(ev: Evenement, c: Champ, v: Valeurs): [number, number] | undefined {
  if (!c.plage_attribut) return undefined;
  const m = String(v.marche ?? "");
  const choix = ev.champs.find((x) => x.cle === "attribut");
  const a = typeof v.attribut === "string" && v.attribut ? v.attribut : choix ? optionsMarche(choix, v)[0] : undefined;
  return a ? c.plage_attribut[m]?.[a] : undefined;
}

function optionsMarche(c: Champ, v: Valeurs): string[] {
  if (Array.isArray(c.options)) return c.options;
  const marche = typeof v.marche === "string" ? v.marche : undefined;
  if (marche && c.options) return c.options[marche] ?? [];
  return Object.values(c.options ?? {}).flat();
}

/** Valeur à envoyer pour un champ dépendant du marché choisi (défaut par marché, liste de segments…). */
function nettoyer(ev: Evenement, v: Valeurs): Valeurs {
  const sortie: Valeurs = { type: "evenement", code: ev.code, periode_effet: v.periode_effet };
  for (const c of ev.champs) {
    if (c.si && Object.entries(c.si).some(([k, x]) => v[k] !== x)) continue;
    let x = v[c.cle];
    if ((c.type === "segments" || c.type === "multi_marche") && x && !Array.isArray(x)) {
      const marche = typeof v.marche === "string" ? v.marche : undefined;
      x = marche ? (x as Record<string, string[]>)[marche] : Object.values(x as Record<string, string[]>).flat();
    }
    if (x !== undefined && x !== "" && !(Array.isArray(x) && x.length === 0)) sortie[c.cle] = x;
  }
  return sortie;
}

export function Actions() {
  const client = useQueryClient();
  const catalogue = useQuery({ queryKey: ["catalogue"], queryFn: () => api.lire<Catalogue>("/api/v1/console/catalogue"), staleTime: Infinity });
  const actions = useQuery({ queryKey: ["console", "actions"], queryFn: () => api.lire<Actions>("/api/v1/console/actions") });
  const retirer = useMutation({
    mutationFn: (rang: number) => api.supprimer<Actions>(`/api/v1/console/actions/${rang}`),
    onSuccess: (a) => client.setQueryData(["console", "actions"], a),
  });
  if (catalogue.isPending || actions.isPending) return <Chargement />;
  if (catalogue.error || actions.error) return <Message type="erreur">{(catalogue.error ?? actions.error)!.message}</Message>;
  const a = actions.data;
  return (
    <div className="space-y-6">
      <section className="carte">
        <h2 className="titre-carte">Actions de la période {a.periode}</h2>
        <p className="mb-3 text-sm text-slate-600">
          Elles s'appliquent à la clôture de la période. Les événements sont annoncés dans les actualités publiées avec les résultats ;
          un prêt augmente aussitôt le budget de l'équipe (il apparaît dans son formulaire).
        </p>
        {a.actions.length === 0 ? <p className="text-sm text-slate-500">Aucune action pour cette période.</p> : (
          <table className="tableau">
            <thead><tr><th>Action</th><th>Détail</th><th>Contrôle</th><th></th></tr></thead>
            <tbody>
              {a.actions.map((l) => (
                <tr key={l.rang}>
                  <td className="font-medium">{l.action.type === "pret" ? `Prêt à ${l.action.entreprise}` : libelleEvenement(catalogue.data, l)}</td>
                  <td className="text-sm text-slate-600">{detail(l)}</td>
                  <td>{l.ok ? <span className="text-emerald-700">✓ accepté</span> : <span className="text-red-700">{l.erreur}</span>}</td>
                  <td>{a.modifiable && (
                    <button className="text-sm text-red-700 hover:underline" disabled={retirer.isPending}
                      onClick={() => confirm("Retirer cette action ?") && retirer.mutate(l.rang)}>Retirer</button>
                  )}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {retirer.error && <div className="mt-3"><Message type="erreur">{retirer.error.message}</Message></div>}
      </section>
      {a.modifiable
        ? <div className="grid gap-6 lg:grid-cols-2"><NouvelEvenement catalogue={catalogue.data} periode={a.periode} /><NouveauPret catalogue={catalogue.data} /></div>
        : <Message type="info">La période est clôturée : les actions de la période suivante se saisiront après publication.</Message>}
    </div>
  );
}

function libelleEvenement(c: Catalogue, l: Ligne): string {
  return c.evenements.find((e) => e.code === l.action.code)?.libelle ?? String(l.action.code);
}

function detail(l: Ligne): string {
  const r = l.resultat ?? l.action;
  if (l.action.type === "pret") {
    return `${fmt.euros(Number(r.montant))} à ${fmt.pourcent(Number(r.taux))} sur ${r.duree} période(s)`;
  }
  const morceaux: string[] = [];
  if (l.resultat) morceaux.push(`annonce en période ${r.periode_annonce}, effet en période ${r.periode_effet}`);
  for (const [k, v] of Object.entries(r)) {
    if (["id", "code", "libelle", "type", "periode_annonce", "periode_effet", "periode"].includes(k)) continue;
    const texte = Array.isArray(v) ? v.map((x) => (typeof x === "string" ? nomChoix(x) : fmt.decimal(Number(x)))).join(", ")
      : typeof v === "number" ? (FRACTIONS.has(k) ? fmt.pourcent(v) : fmt.decimal(v)) : nomChoix(String(v));
    morceaux.push(`${(NOMS_CHAMPS[k] ?? k).toLowerCase()} : ${texte}`);
  }
  return morceaux.join(" · ");
}

function NouvelEvenement({ catalogue, periode }: { catalogue: Catalogue; periode: number }) {
  const client = useQueryClient();
  const [code, setCode] = useState(catalogue.evenements[0].code);
  const ev = catalogue.evenements.find((e) => e.code === code)!;
  const [v, setV] = useState<Valeurs>(() => valeursParDefaut(ev, periode));
  useEffect(() => setV(valeursParDefaut(ev, periode)), [ev, periode]);
  const ajouter = useMutation({
    mutationFn: () => api.envoyer<Actions>("/api/v1/console/actions", { action: nettoyer(ev, v) }),
    onSuccess: (a) => { client.setQueryData(["console", "actions"], a); setV(valeursParDefaut(ev, periode)); },
  });
  const changer = (k: string, x: unknown) => { ajouter.reset(); setV({ ...v, [k]: x }); };
  return (
    <section className="carte space-y-4">
      <h2 className="titre-carte">Annoncer un événement</h2>
      <div>
        <label className="etiquette">Événement</label>
        <select className="champ" value={code} onChange={(e) => { ajouter.reset(); setCode(e.target.value); }}>
          {catalogue.evenements.map((e) => <option key={e.code} value={e.code}>{e.libelle}</option>)}
        </select>
        <p className="mt-1 text-xs text-slate-500">{ev.description}</p>
      </div>
      {ev.champs.filter((c) => !c.si || Object.entries(c.si).every(([k, x]) => v[k] === x)).map((c) => (
        <ChampEvenement key={c.cle} ev={ev} c={c} v={v} changer={changer} />
      ))}
      <div>
        <label className="etiquette">{NOMS_CHAMPS.periode_effet}</label>
        <input type="number" className="champ w-32" min={periode + ev.preavis_min} step={1} value={Number(v.periode_effet)}
          onChange={(e) => changer("periode_effet", Number(e.target.value))} />
        <p className="mt-1 text-xs text-slate-500">
          Annonce en période {periode} ; préavis minimal : {ev.preavis_min} période(s).
        </p>
      </div>
      {ajouter.error && <Message type="erreur">{ajouter.error.message}</Message>}
      <button className="bouton" disabled={ajouter.isPending} onClick={() => ajouter.mutate()}>Ajouter l'événement</button>
    </section>
  );
}

function ChampEvenement({ ev, c, v, changer }: { ev: Evenement; c: Champ; v: Valeurs; changer: (k: string, x: unknown) => void }) {
  const nom = NOMS_CHAMPS[c.cle] ?? c.cle;
  const options = optionsMarche(c, v);
  const valeur = v[c.cle];
  const bornes = useMemo(() => {
    if (c.plage_attribut) return plageAttribut(ev, c, v) ?? [undefined, undefined];
    return [c.min, c.max];
  }, [ev, c, v]);
  if (c.type === "choix" || c.type === "choix_marche") {
    const courant = typeof valeur === "string" && options.includes(valeur) ? valeur : "";
    return (
      <div>
        <label className="etiquette">{nom}</label>
        <select className="champ" value={courant} onChange={(e) => changer(c.cle, e.target.value)}>
          {c.type === "choix_marche" && <option value="">(par défaut)</option>}
          {options.map((o) => <option key={o} value={o}>{nomChoix(o)}</option>)}
        </select>
      </div>
    );
  }
  if (c.type === "segments" || c.type === "multi" || c.type === "multi_marche") {
    const liste: string[] = Array.isArray(valeur) ? valeur
      : valeur && typeof valeur === "object" ? (v.marche ? (valeur as Record<string, string[]>)[String(v.marche)] ?? [] : Object.values(valeur as Record<string, string[]>).flat())
      : [];
    return (
      <div>
        <span className="etiquette">{nom}</span>
        <div className="flex flex-wrap gap-x-4 gap-y-1">
          {options.map((o) => (
            <label key={o} className="flex items-center gap-1 text-sm">
              <input type="checkbox" checked={liste.includes(o)}
                onChange={(e) => changer(c.cle, e.target.checked ? [...liste, o] : liste.filter((x) => x !== o))} />
              {nomChoix(o)}
            </label>
          ))}
        </div>
        {c.type !== "multi" && <p className="mt-1 text-xs text-slate-500">Aucune case cochée : périmètre par défaut du moteur.</p>}
      </div>
    );
  }
  if (c.type === "liste_nombres") {
    const liste = Array.isArray(valeur) ? (valeur as number[]) : [];
    return (
      <div>
        <span className="etiquette">{nom}</span>
        <div className="flex flex-wrap items-center gap-2">
          {liste.map((x, i) => (
            <input key={i} type="number" step="0.005" min={c.min} max={c.max} className="champ w-24" value={x}
              onChange={(e) => changer(c.cle, liste.map((y, j) => (j === i ? Number(e.target.value) : y)))} />
          ))}
          {liste.length < (c.longueur_max ?? 1) && <button className="bouton-secondaire" onClick={() => changer(c.cle, [...liste, 0])}>+ période</button>}
          {liste.length > 1 && <button className="bouton-secondaire" onClick={() => changer(c.cle, liste.slice(0, -1))}>−</button>}
        </div>
        <p className="mt-1 text-xs text-slate-500">En fraction : 0,02 = 2 % ; entre {fmt.pourcent(c.min)} et {fmt.pourcent(c.max)}.</p>
      </div>
    );
  }
  const [bas, haut] = bornes;
  return (
    <div>
      <label className="etiquette">{nom}</label>
      <input type="number" className="champ w-40" step={c.type === "entier" ? 1 : "any"} min={bas} max={haut}
        value={valeur === undefined ? "" : Number(valeur)} onChange={(e) => changer(c.cle, e.target.value === "" ? undefined : Number(e.target.value))} />
      <p className="mt-1 text-xs text-slate-500">
        {bas !== undefined && haut !== undefined && `Entre ${fmt.decimal(bas)} et ${fmt.decimal(haut)}`}
        {FRACTIONS.has(c.cle) && typeof valeur === "number" && ` · soit ${fmt.pourcent(valeur)}`}
      </p>
    </div>
  );
}

function NouveauPret({ catalogue }: { catalogue: Catalogue }) {
  const client = useQueryClient();
  const [entreprise, setEntreprise] = useState(catalogue.pret.entreprises[0]);
  const [montant, setMontant] = useState(2_000_000);
  const [taux, setTaux] = useState(catalogue.pret.taux_defaut);
  const [duree, setDuree] = useState(catalogue.pret.duree_defaut);
  const ajouter = useMutation({
    mutationFn: () => api.envoyer<Actions>("/api/v1/console/actions", { action: { type: "pret", entreprise, montant, taux, duree } }),
    onSuccess: (a) => client.setQueryData(["console", "actions"], a),
  });
  return (
    <section className="carte space-y-4">
      <h2 className="titre-carte">Accorder un prêt</h2>
      <p className="text-sm text-slate-600">
        Le montant s'ajoute au budget de la période ; les intérêts et le remboursement sont prélevés sur la contribution des périodes suivantes.
      </p>
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="etiquette">Entreprise</label>
          <select className="champ" value={entreprise} onChange={(e) => setEntreprise(e.target.value)}>
            {catalogue.pret.entreprises.map((f) => <option key={f}>{f}</option>)}
          </select>
        </div>
        <div>
          <label className="etiquette">Montant (€)</label>
          <input type="number" className="champ" min={0} step={100000} value={montant} onChange={(e) => setMontant(Number(e.target.value))} />
        </div>
        <div>
          <label className="etiquette">Taux annuel</label>
          <input type="number" className="champ" min={0} max={0.99} step={0.005} value={taux} onChange={(e) => setTaux(Number(e.target.value))} />
          <p className="mt-1 text-xs text-slate-500">soit {fmt.pourcent(taux)}</p>
        </div>
        <div>
          <label className="etiquette">Durée (périodes)</label>
          <input type="number" className="champ" min={1} step={1} value={duree} onChange={(e) => setDuree(Number(e.target.value))} />
        </div>
      </div>
      {ajouter.error && <Message type="erreur">{ajouter.error.message}</Message>}
      <button className="bouton" disabled={ajouter.isPending} onClick={() => ajouter.mutate()}>Accorder le prêt</button>
    </section>
  );
}
