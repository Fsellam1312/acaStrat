import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ErreurApi } from "../api";
import { Chargement, Entete, Message, Statut } from "../commun";
import { useFlux } from "../flux";
import { EspaceDecisions, type Section } from "./decisions/Decisions";
import { ContenuSection, Navigation } from "./Espace";
import { useRapportEquipe } from "./rapports/donnees";

type EtatEquipe = {
  session: string;
  entreprise: string;
  nom_entreprise: string;
  periode: number;
  statut: string;
  nb_periodes: number;
  publiee: number;
  soumis: boolean;
  pseudo: string;
  entrainement: boolean;
  generation: number;
};

export function Equipe() {
  const [connecte, setConnecte] = useState(false);
  const etat = useQuery({
    queryKey: ["equipe", "etat"],
    queryFn: () => api.lire<EtatEquipe>("/api/v1/equipe/etat"),
    refetchInterval: connecte ? 30000 : 5000,
    retry: false,
  });
  if (etat.isPending) return <Chargement />;
  if (etat.error instanceof ErreurApi && etat.error.statut === 401) return <Connexion />;
  if (etat.error) return <div className="p-10"><Message type="erreur">{etat.error.message}</Message></div>;
  return <><Flux onChange={setConnecte} /><Accueil etat={etat.data} /></>;
}

/** Flux d'événements serveur, ouvert seulement une fois l'équipe connectée. */
function Flux({ onChange }: { onChange: (connecte: boolean) => void }) {
  const connecte = useFlux("equipe");
  useEffect(() => onChange(connecte), [connecte, onChange]);
  return null;
}

function Connexion() {
  const client = useQueryClient();
  const [code, setCode] = useState("");
  const [pseudo, setPseudo] = useState("");
  const connexion = useMutation({
    mutationFn: () => api.envoyer("/api/v1/equipe/connexion", { code, pseudo }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["equipe"] }),
  });
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-8 p-6">
      <div className="text-center">
        <div className="font-mono text-xs uppercase tracking-[0.3em] text-accent-300">Simulation de stratégie marketing</div>
        <h1 className="mt-3 text-5xl font-bold tracking-tight sm:text-6xl"><span className="degrade">acaStrat</span></h1>
        <p className="mx-auto mt-3 max-w-md text-sm text-slate-500">
          Votre entreprise d'assistants d'IA affronte celles de vos camarades sur deux marchés : Dialoq et Codeq.
        </p>
      </div>
      <form
        className="carte w-full max-w-sm space-y-4 shadow-[0_0_60px_rgb(91_92_240/0.18)]"
        onSubmit={(e) => {
          e.preventDefault();
          connexion.mutate();
        }}
      >
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Connexion de votre équipe</h2>
          <p className="text-sm text-slate-500">Le code d'équipe vous est remis par l'enseignant.</p>
        </div>
        <div>
          <label className="etiquette" htmlFor="code">Code d'équipe</label>
          <input id="code" className="champ font-mono uppercase tracking-widest" value={code} autoComplete="off"
            onChange={(e) => setCode(e.target.value)} placeholder="ABCD2345" required />
        </div>
        <div>
          <label className="etiquette" htmlFor="pseudo">Votre prénom ou pseudonyme</label>
          <input id="pseudo" className="champ" value={pseudo} maxLength={40} onChange={(e) => setPseudo(e.target.value)} />
        </div>
        {connexion.error && <Message type="erreur">{connexion.error.message}</Message>}
        <button className="bouton w-full" disabled={connexion.isPending || code.trim().length < 4}>Se connecter</button>
        <p className="text-center text-sm"><a className="lien" href="/guide" target="_blank" rel="noopener">Lire le guide de l'équipe</a></p>
      </form>
    </div>
  );
}

function Accueil({ etat }: { etat: EtatEquipe }) {
  const client = useQueryClient();
  const [section, setSection] = useState<Section>("tableau");
  const rap = useRapportEquipe(etat.entreprise, etat.publiee);
  const terminee = etat.statut === "terminee";
  const aller = (s: Section) => { setSection(s); window.scrollTo({ top: 0 }); };
  const deconnexion = useMutation({
    mutationFn: () => api.envoyer("/api/v1/equipe/deconnexion"),
    onSuccess: () => client.invalidateQueries({ queryKey: ["equipe"] }),
  });
  // « Lancer la vraie partie » (fin de l'entraînement) : les rapports gardés en mémoire sont ceux de l'entraînement.
  const generation = useRef(etat.generation);
  useEffect(() => {
    if (generation.current === etat.generation) return;
    generation.current = etat.generation;
    client.removeQueries({ queryKey: ["equipe", "rapport"] });
    client.invalidateQueries({ queryKey: ["equipe"] });
    setSection("tableau");
  }, [etat.generation, client]);

  return (
    <div className="min-h-screen">
      <Entete
        large
        titre={`${etat.nom_entreprise} (${etat.entreprise})`}
        sousTitre={`${etat.session}${etat.pseudo ? ` · ${etat.pseudo}` : ""}`}
        droite={
          <>
            {etat.entrainement && <span className="rounded-full border border-amber-400/30 bg-amber-400/10 px-3 py-1 text-xs font-medium text-amber-800">Entraînement</span>}
            <span className="text-sm text-slate-600">Période {etat.periode} / {etat.nb_periodes}</span>
            <Statut statut={etat.statut} />
            <a className="lien text-sm" href="/guide" target="_blank" rel="noopener">Guide</a>
            <button className="bouton-secondaire" onClick={() => deconnexion.mutate()}>Quitter</button>
          </>
        }
      />
      <EspaceDecisions key={etat.generation} periode={etat.periode} statut={etat.statut} actif={!terminee}>
        <div className="mx-auto flex max-w-[92rem] flex-col gap-4 p-3 sm:p-6 lg:flex-row lg:gap-6">
          <Navigation section={section} aller={aller} etudesLivrees={(rap.donnees?.etudes ?? []).map((e) => e.type)} />
          <main className="min-w-0 flex-1 space-y-5">
            {etat.entrainement && (
              <div className="rounded-xl border border-amber-400/30 bg-amber-400/10 px-4 py-3 text-sm text-amber-900">
                <strong>Période d'entraînement.</strong> Explorez les sections, essayez des décisions : ces résultats ne comptent pas.
                Ensuite, la partie recommencera à zéro avec le même code d'équipe.
              </div>
            )}
            {!etat.entrainement && etat.generation > 0 && etat.periode === 1 && etat.publiee === 0 && (
              <Message type="succes">C'est parti : la vraie partie commence. Tout est revenu au point de départ ; vos décisions comptent désormais.</Message>
            )}
            <ContenuSection section={section} rap={rap} aller={aller} terminee={terminee} />
            <p className="text-right text-xs"><a className="lien" href="/api/v1/equipe/export.xlsx">Télécharger vos rapports (Excel)</a></p>
          </main>
        </div>
      </EspaceDecisions>
    </div>
  );
}
