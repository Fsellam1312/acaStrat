import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ErreurApi } from "../api";
import { Chargement, Entete, Message, Statut } from "../commun";
import { useFlux } from "../flux";
import { Actions } from "./Actions";
import { ProjectionClassement } from "./Classement";
import { Exports, Sauvegardes } from "./Exports";
import { Interne } from "./Interne";
import { Salle } from "./Salle";

type Acces = { mot_de_passe_defini: boolean; connecte: boolean };
type EtatConsole = {
  session: null | { id: number; nom: string; graine: number; nb_periodes: number; periode: number; publiee: number; statut: string;
    places: Record<string, string>; entrainement: boolean; generation: number };
  equipes?: { entreprise: string; nom: string; code: string; soumis: boolean; version: number; modifie_le: string | null }[];
  console?: unknown[];
  scenarios: string[];
  adresses?: string[];
};

export function Console() {
  const acces = useQuery({ queryKey: ["console", "acces"], queryFn: () => api.lire<Acces>("/api/v1/console/acces"), retry: false });
  if (acces.isPending) return <Chargement />;
  if (acces.error) {
    const interdit = acces.error instanceof ErreurApi && acces.error.statut === 403;
    return <div className="p-10"><Message type="erreur">{interdit ? "La console n'est accessible que depuis le poste de l'enseignant." : acces.error.message}</Message></div>;
  }
  if (!acces.data.connecte) return <Authentification premiere={!acces.data.mot_de_passe_defini} />;
  return <Tableau />;
}

function Authentification({ premiere }: { premiere: boolean }) {
  const client = useQueryClient();
  const [mdp, setMdp] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const action = useMutation({
    mutationFn: () => api.envoyer(premiere ? "/api/v1/console/mot-de-passe" : "/api/v1/console/connexion", { mot_de_passe: mdp }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["console"] }),
  });
  const invalide = mdp.length < 6 || (premiere && mdp !== confirmation);
  return (
    <div className="flex min-h-screen items-center justify-center p-6">
      <form className="carte w-full max-w-sm space-y-4" onSubmit={(e) => { e.preventDefault(); action.mutate(); }}>
        <div>
          <span className="logo">acaStrat</span>
          <h1 className="mt-4 text-lg font-semibold">Console de l'enseignant</h1>
          <p className="text-sm text-slate-500">{premiere ? "Première utilisation : choisissez un mot de passe (6 caractères au moins)." : "Saisissez votre mot de passe."}</p>
        </div>
        <div>
          <label className="etiquette" htmlFor="mdp">Mot de passe</label>
          <input id="mdp" type="password" className="champ" value={mdp} onChange={(e) => setMdp(e.target.value)} autoFocus />
        </div>
        {premiere && (
          <div>
            <label className="etiquette" htmlFor="mdp2">Confirmation</label>
            <input id="mdp2" type="password" className="champ" value={confirmation} onChange={(e) => setConfirmation(e.target.value)} />
          </div>
        )}
        {action.error && <Message type="erreur">{action.error.message}</Message>}
        <button className="bouton w-full" disabled={invalide || action.isPending}>{premiere ? "Définir le mot de passe" : "Se connecter"}</button>
      </form>
    </div>
  );
}

type Vue = "partie" | "salle" | "actions" | "interne" | "exports";
const VUES: [Vue, string][] = [["partie", "Partie"], ["salle", "Salle et réseau"], ["actions", "Événements et prêts"], ["interne", "Résultats internes"], ["exports", "Exports et sauvegardes"]];

function Tableau() {
  const connecte = useFlux("console");
  const etat = useQuery({ queryKey: ["console", "etat"], queryFn: () => api.lire<EtatConsole>("/api/v1/console/etat"), refetchInterval: connecte ? 20000 : 3000 });
  const [nouvelle, setNouvelle] = useState(false);
  const [vue, setVue] = useState<Vue>("partie");
  if (etat.isPending) return <Chargement />;
  if (etat.error) return <div className="p-10"><Message type="erreur">{etat.error.message}</Message></div>;
  const s = etat.data.session;
  return (
    <div className="min-h-screen">
      <Entete
        titre="Console de l'enseignant"
        sousTitre={s ? `${s.nom} · graine ${s.graine}` : "Aucune session"}
        droite={(
          <>
            <a className="lien text-sm" href="/animation" target="_blank" rel="noopener">Fiche d'animation</a>
            {s?.entrainement && <span className="rounded-full border border-amber-400/30 bg-amber-400/10 px-3 py-1 text-xs font-medium text-amber-800">Entraînement</span>}
            {s && <span className="text-sm text-slate-600">Période {s.periode} / {s.nb_periodes}</span>}
            {s && <Statut statut={s.statut} />}
          </>
        )}
      />
      <main className="mx-auto max-w-6xl space-y-6 p-6">
        {s && !nouvelle ? (
          <>
            <nav className="flex flex-wrap gap-2">
              {VUES.map(([k, l]) => (
                <button key={k} onClick={() => setVue(k)}
                  className={`rounded-md px-4 py-2 text-sm font-medium ${vue === k ? "bg-accent-600 text-white shadow-[0_0_20px_rgb(91_92_240/0.4)]" : "border border-white/[0.07] bg-surface/70 text-slate-700 hover:bg-slate-100"}`}>
                  {l}
                </button>
              ))}
            </nav>
            {vue === "partie" && (
              <>
                <Pilotage etat={etat.data} />
                <button className="bouton-secondaire" onClick={() => setNouvelle(true)}>Nouvelle session…</button>
              </>
            )}
            {vue === "salle" && <Salle equipes={etat.data.equipes} />}
            {vue === "actions" && <Actions />}
            {vue === "interne" && <Interne derniere={derniereSimulee(s)} />}
            {vue === "exports" && <Exports entreprises={Object.keys(s.places)} simulee={derniereSimulee(s) >= 1} />}
          </>
        ) : (
          <>
            <NouvelleSession scenarios={etat.data.scenarios} annuler={s ? () => setNouvelle(false) : undefined} fin={() => setNouvelle(false)} />
            {!s && <Salle />}
            {!s && <Sauvegardes />}
          </>
        )}
      </main>
    </div>
  );
}

/** Dernière période dont les résultats sont calculés (publiés ou non). */
function derniereSimulee(s: NonNullable<EtatConsole["session"]>): number {
  return s.statut === "simulee" || s.statut === "terminee" ? s.periode : s.periode - 1;
}

const PLACES = [
  ["humain", "Équipe d'étudiants"],
  ["defenseur:normal", "Bot défenseur"],
  ["prospecteur:normal", "Bot prospecteur"],
  ["suiveur:normal", "Bot suiveur"],
  ["volume:normal", "Bot volume"],
  ["specialiste:normal", "Bot spécialiste"],
  ["reactif:facile", "Bot réactif (toujours facile)"],
] as const;

function NouvelleSession({ scenarios, annuler, fin }: { scenarios: string[]; annuler?: () => void; fin: () => void }) {
  const client = useQueryClient();
  const [nom, setNom] = useState("Session");
  const [scenario, setScenario] = useState(scenarios[0] ?? "");
  const [periodes, setPeriodes] = useState(8);
  const [places, setPlaces] = useState<Record<string, string>>({});
  const [niveau, setNiveau] = useState("normal");
  const [entrainement, setEntrainement] = useState(true);
  const details = useQuery({
    queryKey: ["console", "scenario", scenario],
    queryFn: () => api.lire<{ entreprises: { id: string; nom: string }[]; description: string }>(`/api/v1/console/scenarios/${encodeURIComponent(scenario)}`),
    enabled: !!scenario,
  });
  useEffect(() => {
    if (details.data) setPlaces(Object.fromEntries(details.data.entreprises.map((e) => [e.id, "humain"])));
  }, [details.data]);
  const creer = useMutation({
    mutationFn: () => api.envoyer("/api/v1/console/sessions", {
      nom, scenario, periodes, entrainement,
      places: Object.fromEntries(Object.entries(places).map(([f, p]) => [f, p === "humain" ? p : p.replace(":normal", `:${niveau}`)])),
    }),
    onSuccess: () => { client.invalidateQueries({ queryKey: ["console"] }); fin(); },
  });
  return (
    <section className="carte max-w-2xl space-y-4">
      <h2 className="titre-carte">Nouvelle session</h2>
      {annuler && <Message type="info">Créer une session termine la session en cours (elle reste enregistrée dans la base).</Message>}
      <div className="grid grid-cols-2 gap-4">
        <div className="col-span-2">
          <label className="etiquette">Nom</label>
          <input className="champ" value={nom} onChange={(e) => setNom(e.target.value)} />
        </div>
        <div>
          <label className="etiquette">Scénario</label>
          <select className="champ" value={scenario} onChange={(e) => setScenario(e.target.value)}>
            {scenarios.map((x) => <option key={x}>{x}</option>)}
          </select>
        </div>
        <div>
          <label className="etiquette">Nombre de périodes</label>
          <input type="number" min={1} max={20} className="champ" value={periodes} onChange={(e) => setPeriodes(Number(e.target.value))} />
        </div>
      </div>
      {details.data && <p className="text-sm text-slate-500">{details.data.description}</p>}
      <div>
        <div className="mb-2 flex items-center justify-between">
          <span className="etiquette !mb-0">Entreprises</span>
          <label className="text-sm text-slate-600">Niveau des bots{" "}
            <select className="ml-1 rounded border border-slate-300 px-2 py-1 text-sm" value={niveau} onChange={(e) => setNiveau(e.target.value)}>
              <option value="facile">facile</option><option value="normal">normal</option><option value="expert">expert</option>
            </select>
          </label>
        </div>
        <div className="space-y-2">
          {details.data?.entreprises.map((e) => (
            <div key={e.id} className="flex items-center gap-3">
              <span className="w-40 text-sm">{e.nom} <span className="text-slate-400">({e.id})</span></span>
              <select className="champ" value={places[e.id] ?? "humain"} onChange={(ev) => setPlaces({ ...places, [e.id]: ev.target.value })}>
                {PLACES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            </div>
          ))}
        </div>
      </div>
      <label className="flex items-start gap-3 rounded-xl border border-white/[0.07] bg-white/[0.03] px-4 py-3 text-sm">
        <input type="checkbox" className="mt-0.5" checked={entrainement} onChange={(e) => setEntrainement(e.target.checked)} />
        <span>
          <span className="font-medium text-slate-900">Commencer par une période d'entraînement</span>
          <span className="block text-slate-500">
            La période 1 sert à découvrir les écrans. Après sa publication, « Lancer la vraie partie » remet tout à zéro :
            mêmes équipes, mêmes codes, et la partie compte à partir de là.
          </span>
        </span>
      </label>
      {creer.error && <Message type="erreur">{creer.error.message}</Message>}
      <div className="flex gap-3">
        <button className="bouton" disabled={creer.isPending || !scenario} onClick={() => creer.mutate()}>
          {creer.isPending ? "Création…" : "Créer la session"}
        </button>
        {annuler && <button className="bouton-secondaire" onClick={annuler}>Annuler</button>}
      </div>
    </section>
  );
}

function Pilotage({ etat }: { etat: EtatConsole }) {
  const client = useQueryClient();
  const s = etat.session!;
  const action = useMutation({
    mutationFn: (chemin: string) => api.envoyer(chemin),
    onSuccess: () => client.invalidateQueries({ queryKey: ["console"] }),
  });
  const renouveler = useMutation({
    mutationFn: (f: string) => api.envoyer(`/api/v1/console/equipes/${f}/code`),
    onSuccess: () => client.invalidateQueries({ queryKey: ["console"] }),
  });
  const recommencer = useMutation({
    mutationFn: () => api.envoyer("/api/v1/console/recommencer"),
    onSuccess: () => client.invalidateQueries({ queryKey: ["console"] }),
  });
  const [projection, setProjection] = useState(false);
  const remises = etat.equipes?.filter((e) => e.soumis).length ?? 0;
  const commencee = s.publiee > 0 || s.statut !== "ouverte" || s.periode > 1;
  return (
    <>
      {projection && <ProjectionClassement fermer={() => setProjection(false)} />}
      {s.entrainement && (
        <section className="carte border-amber-400/25">
          <h2 className="titre-carte">Période d'entraînement</h2>
          {s.publiee === 0 ? (
            <p className="text-sm text-slate-600">
              Les équipes découvrent les écrans : elles saisissent, vous clôturez et publiez comme d'habitude. Ces résultats ne comptent pas.
              Une fois l'entraînement publié et commenté, lancez la vraie partie (même équipes, mêmes codes).
            </p>
          ) : (
            <p className="text-sm text-slate-600">L'entraînement est publié. Commentez les résultats, puis lancez la vraie partie : tout repart de la période 1, avec les mêmes codes d'équipe.</p>
          )}
          <button className={`mt-3 ${s.publiee > 0 ? "bouton" : "bouton-secondaire"}`} disabled={recommencer.isPending || !commencee} onClick={() => {
            if (confirm("Lancer la vraie partie ? Tout ce qui a été joué pendant l'entraînement est effacé (une sauvegarde est faite). Les codes d'équipe ne changent pas.")) recommencer.mutate();
          }}>{recommencer.isPending ? "Remise à zéro…" : "Terminer l'entraînement et lancer la vraie partie"}</button>
          {recommencer.error && <div className="mt-3"><Message type="erreur">{recommencer.error.message}</Message></div>}
        </section>
      )}
      <section className="carte">
        <h2 className="titre-carte">Période {s.periode}</h2>
        <div className="flex flex-wrap items-center gap-3">
          {s.statut === "ouverte" && (
            <button className="bouton" disabled={action.isPending} onClick={() => {
              if (remises < (etat.equipes?.length ?? 0) && !confirm("Toutes les équipes n'ont pas remis leurs décisions. Clôturer quand même ?")) return;
              action.mutate("/api/v1/console/periode/cloturer");
            }}>
              {action.isPending ? "Simulation…" : "Clôturer et simuler"}
            </button>
          )}
          {s.statut === "simulee" && (
            <>
              <button className="bouton" disabled={action.isPending} onClick={() => action.mutate("/api/v1/console/periode/publier")}>Publier les résultats</button>
              <button className="bouton-secondaire" disabled={action.isPending} onClick={() => action.mutate("/api/v1/console/periode/rouvrir")}>Rouvrir la période</button>
            </>
          )}
          {s.statut === "terminee" && <Message type="succes">Partie terminée : les résultats de la dernière période sont publiés.</Message>}
          <span className="text-sm text-slate-600">Décisions remises : {remises} / {etat.equipes?.length ?? 0}</span>
          <button className="bouton-secondaire sm:ml-auto" onClick={() => setProjection(true)}>
            Projeter le classement
          </button>
        </div>
        {action.error && <div className="mt-3"><Message type="erreur">{action.error.message}</Message></div>}
      </section>

      <section className="carte">
        <h2 className="titre-carte">Équipes</h2>
        <div className="mb-4 rounded-md border border-accent-100 bg-accent-50 px-4 py-3 text-sm">
          Adresse à donner aux étudiants (connectés au même Wi-Fi que ce poste) :{" "}
          {etat.adresses?.length
            ? etat.adresses.map((a) => <span key={a} className="ml-2 font-mono text-base font-semibold">{a}</span>)
            : <span className="text-red-700">aucune adresse réseau détectée : ce poste est-il connecté au Wi-Fi ?</span>}
        </div>
        <table className="tableau">
          <thead><tr><th>Entreprise</th><th>Code d'équipe</th><th>Décisions</th><th>Dernière modification</th><th></th></tr></thead>
          <tbody>
            {etat.equipes?.map((e) => (
              <tr key={e.entreprise}>
                <td>{e.nom} <span className="text-slate-400">({e.entreprise})</span></td>
                <td className="font-mono text-lg tracking-widest">{e.code}</td>
                <td>{e.soumis ? <span className="text-emerald-700">✓ remises</span> : e.version > 0 ? "en cours" : "—"}</td>
                <td className="text-sm text-slate-500">{e.modifie_le ?? "—"}</td>
                <td><button className="text-sm text-accent-700 hover:underline" onClick={() => {
                  if (confirm(`Renouveler le code de ${e.entreprise} ? Les membres connectés devront se reconnecter.`)) renouveler.mutate(e.entreprise);
                }}>Nouveau code</button></td>
              </tr>
            ))}
          </tbody>
        </table>
        {!s.entrainement && commencee && (
          <button className="float-right mt-2 text-xs text-slate-500 hover:text-red-700" disabled={recommencer.isPending} onClick={() => {
            if (confirm("Recommencer la partie depuis la période 1 ? Toutes les décisions et tous les résultats sont effacés (une sauvegarde est faite). Les codes d'équipe ne changent pas.")) recommencer.mutate();
          }}>Recommencer la partie…</button>
        )}
        <p className="mt-3 text-xs text-slate-500">
          Bots : {Object.entries(s.places).filter(([, p]) => p !== "humain").map(([f, p]) => `${f} ${p}`).join(", ") || "aucun"}.
        </p>
      </section>
    </>
  );
}
