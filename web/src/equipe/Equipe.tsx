import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ErreurApi } from "../api";
import { Chargement, Entete, Indicateur, Message, Statut } from "../commun";
import { fmt } from "../format";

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
};

export function Equipe() {
  const etat = useQuery({
    queryKey: ["equipe", "etat"],
    queryFn: () => api.lire<EtatEquipe>("/api/v1/equipe/etat"),
    refetchInterval: 5000,
    retry: false,
  });
  if (etat.isPending) return <Chargement />;
  if (etat.error instanceof ErreurApi && etat.error.statut === 401) return <Connexion />;
  if (etat.error) return <div className="p-10"><Message type="erreur">{etat.error.message}</Message></div>;
  return <Accueil etat={etat.data} />;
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
    <div className="flex min-h-screen items-center justify-center p-6">
      <form
        className="carte w-full max-w-sm space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          connexion.mutate();
        }}
      >
        <div>
          <span className="rounded bg-accent-600 px-2 py-1 text-sm font-bold text-white">acaStrat</span>
          <h1 className="mt-4 text-lg font-semibold">Connexion de votre équipe</h1>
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
      </form>
    </div>
  );
}

type Rapport = {
  periode: number;
  actualites: {
    entreprises: { entreprise: string; chiffre_affaires: number; contribution_nette: number; indice: number }[];
    marches: Record<string, { taille_sieges: number; taille_valeur: number; marques: Marque[] }>;
  };
  rapport: { budget_suivant: number };
  coach: { actif: boolean; affiches: { id: string; gravite: string; texte: string; lien: string }[] };
};
type Marque = { marque: string; entreprise: string; nom: string; prix: number; sieges: number; part_volume: number; part_valeur: number };

function Accueil({ etat }: { etat: EtatEquipe }) {
  const client = useQueryClient();
  const [periodeVue, setPeriodeVue] = useState<number | null>(null);
  const vue = periodeVue ?? etat.publiee;
  const rapport = useQuery({
    queryKey: ["equipe", "rapport", vue],
    queryFn: () => api.lire<Rapport>(`/api/v1/equipe/rapports/${vue}`),
  });
  const deconnexion = useMutation({
    mutationFn: () => api.envoyer("/api/v1/equipe/deconnexion"),
    onSuccess: () => client.invalidateQueries({ queryKey: ["equipe"] }),
  });

  return (
    <div className="min-h-screen">
      <Entete
        titre={`${etat.nom_entreprise} (${etat.entreprise})`}
        sousTitre={`${etat.session}${etat.pseudo ? ` · ${etat.pseudo}` : ""}`}
        droite={
          <>
            <span className="text-sm text-slate-600">Période {etat.periode} / {etat.nb_periodes}</span>
            <Statut statut={etat.statut} />
            <button className="bouton-secondaire" onClick={() => deconnexion.mutate()}>Quitter</button>
          </>
        }
      />
      <main className="mx-auto max-w-6xl space-y-6 p-6">
        <Decisions etat={etat} />
        <section className="carte">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h2 className="titre-carte !mb-0">Résultats de fin de période {vue}</h2>
            <div className="flex gap-1">
              {Array.from({ length: etat.publiee + 1 }, (_, p) => (
                <button key={p} onClick={() => setPeriodeVue(p)}
                  className={`rounded px-3 py-1 text-sm ${p === vue ? "bg-accent-600 text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200"}`}>
                  {p}
                </button>
              ))}
            </div>
          </div>
          {rapport.isPending ? <Chargement /> : rapport.error ? <Message type="erreur">{rapport.error.message}</Message> :
            <Synthese rapport={rapport.data} entreprise={etat.entreprise} />}
        </section>
      </main>
    </div>
  );
}

function Synthese({ rapport, entreprise }: { rapport: Rapport; entreprise: string }) {
  const moi = rapport.actualites.entreprises.find((e) => e.entreprise === entreprise);
  const marques = Object.entries(rapport.actualites.marches).flatMap(([marche, m]) => m.marques.map((b) => ({ ...b, marche })));
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Indicateur libelle="Chiffre d'affaires" valeur={fmt.euros(moi?.chiffre_affaires)} />
        <Indicateur libelle="Contribution nette" valeur={fmt.euros(moi?.contribution_nette)} />
        <Indicateur libelle="Indice de performance" valeur={fmt.decimal(moi?.indice)} />
        <Indicateur libelle="Budget de la période suivante" valeur={fmt.euros(rapport.rapport.budget_suivant / 100)} />
      </div>
      <div className="overflow-x-auto">
        <table className="tableau">
          <thead>
            <tr><th>Marque</th><th>Entreprise</th><th>Marché</th><th className="nombre">Prix</th><th className="nombre">Sièges vendus</th>
              <th className="nombre">Part en volume</th><th className="nombre">Part en valeur</th></tr>
          </thead>
          <tbody>
            {marques.map((b) => (
              <tr key={b.marque} className={b.entreprise === entreprise ? "bg-accent-50 font-medium" : ""}>
                <td>{b.nom} <span className="text-xs text-slate-400">{b.marque}</span></td>
                <td>{b.entreprise}</td><td>{b.marche}</td>
                <td className="nombre">{fmt.prix(b.prix)}</td><td className="nombre">{fmt.entier(b.sieges)}</td>
                <td className="nombre">{fmt.pourcent(b.part_volume)}</td><td className="nombre">{fmt.pourcent(b.part_valeur)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rapport.coach.actif && rapport.coach.affiches.length > 0 && (
        <div className="space-y-2">
          <h3 className="titre-carte">Coach</h3>
          {rapport.coach.affiches.map((m) => (
            <Message key={m.id} type={m.gravite === "alerte" ? "erreur" : "info"}>
              {m.texte} <span className="text-xs opacity-70">Voir : {m.lien}.</span>
            </Message>
          ))}
        </div>
      )}
    </div>
  );
}

type Formulaire = { periode: number; modifiable: boolean; version: number; soumis: boolean; auteur: string | null; modifie_le: string | null;
  aide: { budget: number } };

function Decisions({ etat }: { etat: EtatEquipe }) {
  const client = useQueryClient();
  const form = useQuery({
    queryKey: ["equipe", "formulaire", etat.periode, etat.statut],
    queryFn: () => api.lire<Formulaire>("/api/v1/equipe/formulaire"),
    enabled: etat.statut !== "terminee",
  });
  const soumettre = useMutation({
    mutationFn: (version: number) => api.envoyer("/api/v1/equipe/soumettre", { version }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["equipe"] }),
  });
  if (etat.statut === "terminee") return <Message type="info">La partie est terminée. Merci !</Message>;
  if (!form.data) return null;
  const f = form.data;
  return (
    <section className="carte">
      <h2 className="titre-carte">Décisions de la période {f.periode}</h2>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="text-sm text-slate-600">
          <div>Budget disponible : <span className="font-semibold text-slate-800">{fmt.euros(f.aide.budget)}</span></div>
          <div>
            {f.version === 0 ? "Décisions de la période précédente reconduites (rien n'a encore été modifié)." :
              `Version ${f.version} enregistrée${f.auteur ? ` par ${f.auteur}` : ""}.`}
          </div>
          <div className="mt-1 text-xs text-slate-500">Les formulaires détaillés (mix, R&D, portefeuille, études…) arrivent dans la prochaine version de l'interface.</div>
        </div>
        <div className="flex items-center gap-3">
          {f.soumis && <span className="text-sm font-medium text-emerald-700">✓ Décisions remises</span>}
          <button className="bouton" disabled={!f.modifiable || f.soumis || soumettre.isPending} onClick={() => soumettre.mutate(f.version)}>
            Vérifier et remettre
          </button>
        </div>
      </div>
      {soumettre.error && <div className="mt-3"><Message type="erreur">{soumettre.error.message}</Message></div>}
      {!f.modifiable && <div className="mt-3"><Message type="info">La période est clôturée : les résultats seront publiés par l'enseignant.</Message></div>}
    </section>
  );
}
