import { useCallback, useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ErreurApi } from "../../api";
import { Chargement, Message } from "../../commun";
import { fmt } from "../../format";
import { libelle } from "../libelles";
import { ErreurContexte, LectureSeule } from "./champs";
import {
  marquesEquipe, OngletCapacite, OngletEtudes, OngletForce, OngletInitiatives, OngletJournal, OngletMix, OngletPortefeuille, OngletRD,
} from "./onglets";
import type { Formulaire, JeuDecisions, Journal, ResultatVerification } from "./types";

const ONGLETS = [
  ["mix", "Marques et publicité"],
  ["force_commerciale", "Force commerciale"],
  ["capacite", "Capacité"],
  ["rd", "R&D"],
  ["portefeuille", "Portefeuille"],
  ["etudes", "Études"],
  ["initiatives", "Initiatives"],
  ["journal", "Journal"],
] as const;
type Onglet = (typeof ONGLETS)[number][0];

/** Onglet concerné par un chemin d'erreur du moteur (« mix.F1-D-01.prix », « rd[2].budget »…). */
function ongletDe(chemin: string): Onglet | null {
  const tete = chemin.split(/[.[]/)[0];
  if (tete === "estimations_immediates") return "rd";
  return (ONGLETS.find(([k]) => k === tete)?.[0] as Onglet | undefined) ?? null;
}

const DELAI_ENREGISTREMENT = 1200;

export function Decisions({ periode, statut }: { periode: number; statut: string }) {
  const form = useQuery({
    queryKey: ["equipe", "formulaire", periode, statut],
    queryFn: () => api.lire<Formulaire>("/api/v1/equipe/formulaire"),
    refetchInterval: 10000,
  });
  if (form.isPending) return <Chargement />;
  if (form.error) return <Message type="erreur">{form.error.message}</Message>;
  return <Editeur key={`${form.data.periode}-${form.data.modifiable}`} serveur={form.data} recharger={() => form.refetch()} />;
}

function Editeur({ serveur, recharger }: { serveur: Formulaire; recharger: () => void }) {
  const client = useQueryClient();
  const aide = serveur.aide;
  const [d, setD] = useState<JeuDecisions>(serveur.decisions);
  const [journal, setJournalLocal] = useState<Journal>(serveur.journal);
  const [version, setVersion] = useState(serveur.version);
  const [soumis, setSoumis] = useState(serveur.soumis);
  const [auteur, setAuteur] = useState(serveur.auteur);
  const [modifie, setModifie] = useState(false);
  const [etatEnregistrement, setEtatEnregistrement] = useState<"" | "attente" | "encours" | "erreur" | "conflit">("");
  const [messageEnregistrement, setMessageEnregistrement] = useState("");
  const [verif, setVerif] = useState<ResultatVerification | null>(null);
  const [derniereValidation, setDerniereValidation] = useState<ResultatVerification["validation"]>(null);
  const [verifEnCours, setVerifEnCours] = useState(false);
  const [onglet, setOnglet] = useState<Onglet>("mix");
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
  const ongletErreur = erreur ? ongletDe(erreur.chemin) : null;
  const marques = marquesEquipe(aide, d);
  const props = { d, maj, aide };

  return (
    <LectureSeule.Provider value={lecture}>
      <ErreurContexte.Provider value={erreur?.chemin ?? null}>
        <div className="grid grid-cols-[minmax(0,1fr)] items-start gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
          <section className="carte">
            <nav className="-mx-4 -mt-4 mb-5 flex gap-1 overflow-x-auto border-b border-slate-200 px-3 pt-2 sm:-mx-5 sm:-mt-5">
              {ONGLETS.map(([k, l]) => (
                <button key={k} onClick={() => setOnglet(k)}
                  className={`relative shrink-0 whitespace-nowrap rounded-t-md px-3 py-2 text-sm font-medium ${onglet === k ? "border border-b-white border-slate-200 bg-white text-accent-700 -mb-px" : "text-slate-600 hover:text-slate-900"}`}>
                  {l}
                  {ongletErreur === k && <span className="absolute right-1 top-1.5 h-2 w-2 rounded-full bg-red-500" />}
                </button>
              ))}
            </nav>
            {lecture && <div className="mb-4"><Message type="info">La période est clôturée : vos décisions ne sont plus modifiables.</Message></div>}
            {(serveur.prets ?? []).map((p, i) => (
              <div key={i} className="mb-4">
                <Message type="info">
                  L'animateur vous a accordé un prêt de {fmt.euros(p.montant)} au taux de {fmt.pourcent(p.taux)} sur {p.duree} périodes. Il est déjà inclus dans votre budget de la période.
                </Message>
              </div>
            ))}
            {onglet === "mix" && <OngletMix {...props} />}
            {onglet === "force_commerciale" && <OngletForce {...props} />}
            {onglet === "capacite" && <OngletCapacite {...props} />}
            {onglet === "rd" && <OngletRD {...props} />}
            {onglet === "portefeuille" && <OngletPortefeuille {...props} />}
            {onglet === "etudes" && <OngletEtudes {...props} />}
            {onglet === "initiatives" && <OngletInitiatives {...props} />}
            {onglet === "journal" && <OngletJournal journal={journal} setJournal={setJournal} marques={marques} />}
          </section>

          <aside className="space-y-4 lg:sticky lg:top-4">
            <section className="carte space-y-3">
              <h2 className="titre-carte !mb-0">Période {serveur.periode}</h2>
              <EtatEnregistrement etat={etatEnregistrement} message={messageEnregistrement} modifie={modifie} version={version}
                auteur={auteur} repartir={repartir} />
              {erreur && (
                <Message type="erreur">
                  <div className="font-medium">À corriger avant de remettre :</div>
                  <div>{erreur.message}</div>
                  {ongletErreur && ongletErreur !== onglet && (
                    <button className="mt-1 text-xs font-medium underline" onClick={() => setOnglet(ongletErreur)}>
                      Aller à l'onglet {ONGLETS.find(([k]) => k === ongletErreur)?.[1]}
                    </button>
                  )}
                </Message>
              )}
              {soumis ? (
                <Message type="succes">Décisions remises. Vous pouvez encore les modifier tant que la période est ouverte : il faudra alors les remettre à nouveau.</Message>
              ) : !lecture && (
                <Note>Le dernier état enregistré est joué à la clôture s'il est valide, même sans être remis. « Remettre » signale à l'enseignant que vous avez terminé.</Note>
              )}
              {!lecture && (
                <button className="bouton w-full" disabled={soumis || modifie || etatEnregistrement !== "" || !!erreur || verifEnCours || remettre.isPending}
                  onClick={() => remettre.mutate()}>
                  {soumis ? "✓ Remises" : remettre.isPending ? "Remise…" : "Remettre les décisions"}
                </button>
              )}
              {remettre.error && <Message type="erreur">{remettre.error.message}</Message>}
              {!lecture && (
                <button className="w-full text-xs text-slate-500 hover:underline" onClick={() => {
                  if (confirm("Revenir aux décisions de la période précédente (reconduction) ? Vos saisies de cette période seront perdues.")) {
                    maj((x) => Object.assign(x, structuredClone(aide.defaut)));
                  }
                }}>Revenir aux décisions reconduites</button>
              )}
            </section>
            <Budget budget={aide.budget} v={derniereValidation} perime={!!erreur} enCours={verifEnCours} marques={marques} />
          </aside>
        </div>
      </ErreurContexte.Provider>
    </LectureSeule.Provider>
  );
}

function Note({ children }: { children: React.ReactNode }) {
  return <p className="text-xs leading-relaxed text-slate-500">{children}</p>;
}

function EtatEnregistrement({ etat, message, modifie, version, auteur, repartir }: {
  etat: string; message: string; modifie: boolean; version: number; auteur: string | null; repartir: () => void;
}) {
  if (etat === "conflit") {
    return (
      <Message type="erreur">
        Un coéquipier a enregistré d'autres décisions entre-temps.{" "}
        <button className="font-medium underline" onClick={repartir}>Charger sa version</button> (vos dernières saisies seront perdues).
      </Message>
    );
  }
  if (etat === "erreur") return <Message type="erreur">Enregistrement impossible : {message}. Nouvel essai à la prochaine saisie.</Message>;
  const texte = etat === "encours" ? "Enregistrement…" : modifie || etat === "attente" ? "Modifications en cours…"
    : version === 0 ? "Décisions reconduites de la période précédente." : `Enregistré (version ${version}${auteur ? `, par ${auteur}` : ""}).`;
  return <div className="text-sm text-slate-600">{texte}</div>;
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
