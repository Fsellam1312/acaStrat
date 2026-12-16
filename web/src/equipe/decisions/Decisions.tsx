import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ErreurApi } from "../../api";
import { Chargement, Message } from "../../commun";
import { fmt } from "../../format";
import { libelle } from "../libelles";
import { ErreurContexte, LectureSeule } from "./champs";
import { marquesEquipe, type MarqueEquipe } from "./onglets";
import type { Formulaire, JeuDecisions, Journal, ResultatVerification } from "./types";

/** Sections de l'espace équipe : chaque section réunit les données d'un domaine et les décisions qui s'y rapportent. */
export type Section = "tableau" | "marche" | "produits" | "positionnement" | "prix" | "communication" | "force" | "capacite" | "rd"
  | "finances" | "envoi";

/** Section concernée par un chemin d'erreur du moteur (« mix.F1-D-01.prix », « rd[2].budget »…). */
export function sectionDe(chemin: string): Section | null {
  const morceaux = chemin.split(/[.[\]]+/).filter(Boolean);
  const tete = morceaux[0];
  if (tete === "mix") {
    const champ = morceaux[2];
    if (champ === "prix") return "prix";
    if (champ === "plan_capacite") return "capacite";
    if (champ === "objectifs_perceptuels") return "positionnement";
    return "communication";
  }
  const table: Record<string, Section> = {
    force_commerciale: "force", capacite: "capacite", rd: "rd", estimations_immediates: "rd", portefeuille: "produits",
    etudes: "marche", initiatives: "finances", journal: "envoi",
  };
  return table[tete] ?? null;
}

const DELAI_ENREGISTREMENT = 1200;

type EtatEnreg = "" | "attente" | "encours" | "erreur" | "conflit";

/** Tout ce dont les sections ont besoin pour afficher et modifier les décisions de la période. */
export type EditeurValeur = {
  periode: number;
  d: JeuDecisions;
  maj: (f: (x: JeuDecisions) => void) => void;
  aide: Formulaire["aide"];
  lecture: boolean;
  marques: MarqueEquipe[];
  journal: Journal;
  setJournal: (j: Journal) => void;
  prets: NonNullable<Formulaire["prets"]>;
  erreur: { chemin: string; message: string } | null;
  sectionErreur: Section | null;
  soumis: boolean;
  modifie: boolean;
  version: number;
  auteur: string | null;
  etatEnregistrement: EtatEnreg;
  messageEnregistrement: string;
  validation: ResultatVerification["validation"];
  verifEnCours: boolean;
  remettre: () => void;
  remiseEnCours: boolean;
  erreurRemise: string | null;
  repartir: () => void;
  reconduire: () => void;
};

const EditeurContexte = createContext<EditeurValeur | null>(null);
/** Décisions de la période en cours (null pendant le chargement ou quand la partie est terminée). */
export const useEditeur = () => useContext(EditeurContexte);

/** Charge le formulaire de la période et le met à disposition des sections ; les enfants restent affichés pendant le chargement. */
export function EspaceDecisions({ periode, statut, actif, children }: { periode: number; statut: string; actif: boolean; children: ReactNode }) {
  const form = useQuery({
    queryKey: ["equipe", "formulaire", periode, statut],
    queryFn: () => api.lire<Formulaire>("/api/v1/equipe/formulaire"),
    refetchInterval: 10000,
    enabled: actif,
  });
  if (!actif || !form.data) return <EditeurContexte.Provider value={null}>{children}</EditeurContexte.Provider>;
  return <Editeur key={`${form.data.periode}-${form.data.modifiable}`} serveur={form.data} recharger={() => form.refetch()}>{children}</Editeur>;
}

function Editeur({ serveur, recharger, children }: { serveur: Formulaire; recharger: () => void; children: ReactNode }) {
  const client = useQueryClient();
  const aide = serveur.aide;
  const [d, setD] = useState<JeuDecisions>(serveur.decisions);
  const [journal, setJournalLocal] = useState<Journal>(serveur.journal);
  const [version, setVersion] = useState(serveur.version);
  const [soumis, setSoumis] = useState(serveur.soumis);
  const [auteur, setAuteur] = useState(serveur.auteur);
  const [modifie, setModifie] = useState(false);
  const [etatEnregistrement, setEtatEnregistrement] = useState<EtatEnreg>("");
  const [messageEnregistrement, setMessageEnregistrement] = useState("");
  const [verif, setVerif] = useState<ResultatVerification | null>(null);
  const [derniereValidation, setDerniereValidation] = useState<ResultatVerification["validation"]>(null);
  const [verifEnCours, setVerifEnCours] = useState(false);
  const revision = useRef(0);
  const lecture = !serveur.modifiable;

  // Valeurs courantes pour l'enregistrement asynchrone (les fermetures des minuteurs seraient périmées).
  const versionRef = useRef(serveur.version);
  const dRef = useRef(d);
  const journalRef = useRef(journal);
  dRef.current = d;
  journalRef.current = journal;
  const enCours = useRef(false);
  const aRelancer = useRef(false);

  // Un coéquipier a enregistré une version plus récente : on l'adopte si l'on n'a rien modifié localement.
  useEffect(() => {
    if (modifie || enCours.current) return;
    if (serveur.version > versionRef.current) {
      versionRef.current = serveur.version;
      setD(serveur.decisions);
      setJournalLocal(serveur.journal);
      setVersion(serveur.version);
      setAuteur(serveur.auteur);
    }
    if (serveur.version === versionRef.current) setSoumis(serveur.soumis);
  }, [serveur, modifie]);

  const verifier = useCallback(async (decisions: JeuDecisions) => {
    setVerifEnCours(true);
    try {
      const r = await api.envoyer<ResultatVerification>("/api/v1/equipe/verifier", { decisions });
      setVerif(r);
      if (r.validation) setDerniereValidation(r.validation);
    } catch {
      // le contrôle sera refait à la prochaine modification
    } finally {
      setVerifEnCours(false);
    }
  }, []);

  useEffect(() => { void verifier(serveur.decisions); }, [verifier, serveur.decisions]);

  // Enregistrements successifs (jamais deux à la fois), puis contrôle par le serveur.
  const enregistrer = useCallback(async () => {
    if (enCours.current) { aRelancer.current = true; return; }
    enCours.current = true;
    setEtatEnregistrement("encours");
    try {
      do {
        aRelancer.current = false;
        const r = revision.current;
        const decisions = dRef.current;
        const rep = await api.remplacer<{ version: number }>("/api/v1/equipe/formulaire",
          { version: versionRef.current, decisions, journal: journalRef.current });
        versionRef.current = rep.version;
        setVersion(rep.version);
        setSoumis(false);
        setAuteur(null);
        if (revision.current === r) setModifie(false);
        void verifier(decisions);
      } while (aRelancer.current);
      setEtatEnregistrement("");
    } catch (e) {
      if (e instanceof ErreurApi && e.statut === 409) {
        setEtatEnregistrement("conflit");
      } else {
        setEtatEnregistrement("erreur");
        setMessageEnregistrement(e instanceof Error ? e.message : "erreur");
      }
    } finally {
      enCours.current = false;
    }
  }, [verifier]);

  useEffect(() => {
    if (!modifie || lecture || etatEnregistrement === "conflit") return;
    if (!enCours.current) setEtatEnregistrement("attente");
    const minuteur = setTimeout(() => { void enregistrer(); }, DELAI_ENREGISTREMENT);
    return () => clearTimeout(minuteur);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [d, journal, modifie]);

  const maj = (f: (x: JeuDecisions) => void) => {
    if (lecture) return;
    const copie = structuredClone(d);
    f(copie);
    revision.current += 1;
    setD(copie);
    setModifie(true);
  };
  const setJournal = (j: Journal) => {
    if (lecture) return;
    revision.current += 1;
    setJournalLocal(j);
    setModifie(true);
  };

  const remettre = useMutation({
    mutationFn: () => api.envoyer<{ soumis: boolean }>("/api/v1/equipe/soumettre", { version: versionRef.current }),
    onSuccess: () => { setSoumis(true); client.invalidateQueries({ queryKey: ["equipe"] }); },
  });

  const repartir = () => {
    versionRef.current = -1;  // la version du serveur sera adoptée au prochain chargement
    setEtatEnregistrement("");
    setModifie(false);
    recharger();
  };

  const erreur = verif?.erreur ?? null;
  const valeur: EditeurValeur = {
    periode: serveur.periode, d, maj, aide, lecture, marques: marquesEquipe(aide, d), journal, setJournal, prets: serveur.prets ?? [],
    erreur, sectionErreur: erreur ? sectionDe(erreur.chemin) : null, soumis, modifie, version, auteur, etatEnregistrement,
    messageEnregistrement, validation: derniereValidation, verifEnCours, remettre: () => remettre.mutate(), remiseEnCours: remettre.isPending,
    erreurRemise: remettre.error ? remettre.error.message : null, repartir,
    reconduire: () => maj((x) => Object.assign(x, structuredClone(aide.defaut))),
  };
  return (
    <EditeurContexte.Provider value={valeur}>
      <LectureSeule.Provider value={lecture}>
        <ErreurContexte.Provider value={erreur?.chemin ?? null}>{children}</ErreurContexte.Provider>
      </LectureSeule.Provider>
    </EditeurContexte.Provider>
  );
}

/** Peut-on remettre maintenant ? */
const remettable = (e: EditeurValeur) =>
  !e.soumis && !e.modifie && e.etatEnregistrement === "" && !e.erreur && !e.verifEnCours && !e.remiseEnCours;

/** Bandeau compact, en haut de chaque section : enregistrement, budget restant, erreur à corriger, remise. */
export function BarreEtat({ aller }: { aller: (s: Section) => void }) {
  const e = useEditeur();
  if (!e) return null;
  const v = e.validation;
  const budget = e.aide.budget;
  const reste = v ? budget - v.engagements_avant : null;
  const part = v && budget > 0 ? Math.min(1, v.engagements_avant / budget) : 0;
  return (
    <div className="carte !py-3 space-y-2">
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
        <div className="text-sm font-semibold text-slate-900">Décisions de la période {e.periode}</div>
        <div className="min-w-0 flex-1 text-xs"><EtatEnregistrement e={e} /></div>
        <div className="flex min-w-[14rem] flex-1 items-center gap-3">
          <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100" title="Part du budget engagée">
            <div className={`h-full rounded-full ${reste != null && reste < 0 ? "bg-red-500" : "bg-accent-500"}`} style={{ width: `${(reste != null && reste < 0 ? 1 : part) * 100}%` }} />
          </div>
          <span className={`whitespace-nowrap text-sm tabular-nums ${reste != null && reste < 0 ? "font-semibold text-red-700" : "text-slate-700"}`}>
            {reste == null ? "—" : reste < 0 ? `Dépassement ${fmt.euros(-reste)}` : `Reste ${fmt.euros(reste)}`}
          </span>
        </div>
        {!e.lecture && (
          e.soumis ? <span className="text-sm font-medium text-emerald-700">✓ Remises</span>
            : <button className="bouton !py-1.5" disabled={!remettable(e)} onClick={e.remettre}>{e.remiseEnCours ? "Remise…" : "Remettre"}</button>
        )}
      </div>
      {e.erreur && (
        <div className="text-sm text-red-700">
          À corriger : {e.erreur.message}{" "}
          {e.sectionErreur && <button className="font-medium underline" onClick={() => aller(e.sectionErreur!)}>Y aller</button>}
        </div>
      )}
      {e.lecture && <div className="text-sm text-slate-600">La période est clôturée : vos décisions ne sont plus modifiables.</div>}
    </div>
  );
}

/** Section « Envoi » : état complet, budget détaillé, remise. */
export function PanneauEnvoi({ aller }: { aller: (s: Section) => void }) {
  const e = useEditeur();
  if (!e) return <Chargement />;
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <section className="carte space-y-3">
        <h2 className="titre-carte !mb-0">Période {e.periode}</h2>
        <EtatEnregistrement e={e} />
        {e.prets.map((p, i) => (
          <Message key={i} type="info">
            L'animateur vous a accordé un prêt de {fmt.euros(p.montant)} au taux de {fmt.pourcent(p.taux)} sur {p.duree} périodes. Il est déjà inclus dans votre budget de la période.
          </Message>
        ))}
        {e.erreur && (
          <Message type="erreur">
            <div className="font-medium">À corriger avant de remettre :</div>
            <div>{e.erreur.message}</div>
            {e.sectionErreur && (
              <button className="mt-1 text-xs font-medium underline" onClick={() => aller(e.sectionErreur!)}>Aller à la section concernée</button>
            )}
          </Message>
        )}
        {e.soumis ? (
          <Message type="succes">Décisions remises. Vous pouvez encore les modifier tant que la période est ouverte : il faudra alors les remettre à nouveau.</Message>
        ) : !e.lecture && (
          <Note>Le dernier état enregistré est joué à la clôture s'il est valide, même sans être remis. « Remettre » signale à l'enseignant que vous avez terminé.</Note>
        )}
        {!e.lecture && (
          <button className="bouton w-full" disabled={!remettable(e)} onClick={e.remettre}>
            {e.soumis ? "✓ Remises" : e.remiseEnCours ? "Remise…" : "Remettre les décisions"}
          </button>
        )}
        {e.erreurRemise && <Message type="erreur">{e.erreurRemise}</Message>}
        {!e.lecture && (
          <button className="w-full text-xs text-slate-500 hover:underline" onClick={() => {
            if (confirm("Revenir aux décisions de la période précédente (reconduction) ? Vos saisies de cette période seront perdues.")) e.reconduire();
          }}>Revenir aux décisions reconduites</button>
        )}
      </section>
      <Budget budget={e.aide.budget} v={e.validation} perime={!!e.erreur} enCours={e.verifEnCours} marques={e.marques} />
    </div>
  );
}

function Note({ children }: { children: React.ReactNode }) {
  return <p className="text-xs leading-relaxed text-slate-500">{children}</p>;
}

function EtatEnregistrement({ e }: { e: EditeurValeur }) {
  if (e.etatEnregistrement === "conflit") {
    return (
      <Message type="erreur">
        Un coéquipier a enregistré d'autres décisions entre-temps.{" "}
        <button className="font-medium underline" onClick={e.repartir}>Charger sa version</button> (vos dernières saisies seront perdues).
      </Message>
    );
  }
  if (e.etatEnregistrement === "erreur") return <span className="text-red-700">Enregistrement impossible : {e.messageEnregistrement}. Nouvel essai à la prochaine saisie.</span>;
  const texte = e.etatEnregistrement === "encours" ? "Enregistrement…" : e.modifie || e.etatEnregistrement === "attente" ? "Modifications en cours…"
    : e.version === 0 ? "Décisions reconduites de la période précédente." : `Enregistré (version ${e.version}${e.auteur ? `, par ${e.auteur}` : ""}).`;
  return <span className="text-sm text-slate-600">{texte}</span>;
}

const MOTIFS: Record<string, string> = {
  variation: "variation de prix limitée",
  controle_prix: "contrôle des prix",
  anti_dumping: "prix minimal (anti-dumping)",
};

function Budget({ budget, v, perime, enCours, marques }: {
  budget: number; v: ResultatVerification["validation"]; perime: boolean; enCours: boolean; marques: { id: string; nom: string }[];
}) {
  const nom = (id: string | null) => (id ? marques.find((m) => m.id === id)?.nom ?? id : "");
  const avant: Record<string, number> = { ...(v?.engagements ?? {}) };
  for (const c of v?.coupes ?? []) avant[c.categorie] = (avant[c.categorie] ?? 0) + c.montant;
  const reste = v ? budget - v.engagements_avant : null;
  return (
    <section className="carte space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="titre-carte !mb-0">Budget</h2>
        {enCours ? <span className="text-xs text-slate-400">contrôle…</span>
          : perime && v && <span className="text-xs text-slate-400">dernier contrôle valide</span>}
      </div>
      <dl className="space-y-1 text-sm">
        <div className="flex justify-between"><dt>Budget disponible</dt><dd className="font-semibold tabular-nums">{fmt.euros(budget)}</dd></div>
        <div className="flex justify-between"><dt>Dépenses prévues</dt><dd className="tabular-nums">{fmt.euros(v?.engagements_avant)}</dd></div>
        <div className={`flex justify-between font-semibold ${reste != null && reste < 0 ? "text-red-700" : "text-emerald-700"}`}>
          <dt>{reste != null && reste < 0 ? "Dépassement" : "Reste"}</dt><dd className="tabular-nums">{fmt.euros(reste == null ? null : Math.abs(reste))}</dd>
        </div>
      </dl>
      {v && (
        <table className="w-full text-xs">
          <tbody>
            {Object.entries(avant).filter(([, x]) => x > 0).map(([k, x]) => (
              <tr key={k} className="border-t border-slate-100">
                <td className="py-1 pr-2 text-slate-600">{libelle(k)}</td>
                <td className="py-1 text-right tabular-nums">{fmt.euros(x)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {reste != null && reste < 0 && (
        <Message type="erreur">
          Budget dépassé : des coupes automatiques seront appliquées (d'abord l'achat d'espace publicitaire, puis la recherche publicitaire,
          puis les études de la dernière à la première…). Réduisez vos dépenses pour garder la main.
        </Message>
      )}
      {v && v.coupes.length > 0 && (
        <ul className="space-y-1 text-xs text-red-800">
          {v.coupes.map((c, i) => <li key={i}>Coupe de {fmt.euros(c.montant)} : {libelle(c.categorie)}{c.ref && !c.ref.includes(":") ? ` (${nom(c.ref)})` : ""}</li>)}
        </ul>
      )}
      {v && v.depassement_force_commerciale > 0 && (
        <Message type="erreur">La force commerciale seule dépasse le budget de {fmt.euros(v.depassement_force_commerciale)} : elle n'est pas coupée, ce dépassement sera prélevé.</Message>
      )}
      {v && v.ecretages.length > 0 && (
        <div className="space-y-1">
          <div className="text-xs font-semibold text-amber-800">Prix ajustés par les règles</div>
          <ul className="space-y-1 text-xs text-amber-900">
            {v.ecretages.map((e, i) => (
              <li key={i}>{nom(e.marque)} : {fmt.prix(e.demande)} → {fmt.prix(e.applique)} ({MOTIFS[e.motif] ?? e.motif})</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
