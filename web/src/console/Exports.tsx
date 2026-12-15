// Exports (classeurs Excel, manifeste rejouable) et sauvegardes de la base (téléchargement, restauration).

import { useRef } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { Message } from "../commun";
import { fmt } from "../format";

export function Exports({ entreprises, simulee }: { entreprises: string[]; simulee: boolean }) {
  return (
    <div className="space-y-6">
      <section className="carte space-y-3">
        <h2 className="titre-carte">Exports de la partie</h2>
        {!simulee && <Message type="info">Aucune période simulée pour l'instant : les exports contiennent la période 0.</Message>}
        <ul className="space-y-2 text-sm">
          <li><a className="lien" href="/api/v1/console/export/partie.xlsx">Classeur complet de la partie (Excel)</a>
            <span className="text-slate-500"> — indice, comptes, marques, prêts, contrôles, grand livre, toutes entreprises</span></li>
          <li><a className="lien" href="/api/v1/console/export/manifeste.json">Manifeste de la partie (JSON)</a>
            <span className="text-slate-500"> — décisions, actions et empreintes : rejouable à l'identique avec <code>acastrat rejouer</code></span></li>
          <li>Rapports d'une entreprise (Excel, tel que l'équipe les voit) :{" "}
            {entreprises.map((f) => <a key={f} className="lien ml-2" href={`/api/v1/console/export/equipes/${f}.xlsx`}>{f}</a>)}
          </li>
        </ul>
      </section>
      <Sauvegardes />
    </div>
  );
}

export function Sauvegardes() {
  const client = useQueryClient();
  const fichier = useRef<HTMLInputElement>(null);
  const liste = useQuery({ queryKey: ["console", "sauvegardes"], queryFn: () => api.lire<{ sauvegardes: { nom: string; taille: number }[] }>("/api/v1/console/sauvegardes") });
  const restaurer = useMutation({
    mutationFn: (f: File) => api.envoyerFichier("/api/v1/console/restaurer", f),
    onSuccess: () => { client.invalidateQueries(); if (fichier.current) fichier.current.value = ""; },
  });
  return (
    <section className="carte space-y-4">
      <h2 className="titre-carte">Sauvegardes</h2>
      <p className="text-sm text-slate-600">
        La base est sauvegardée automatiquement à chaque publication, dans le dossier <code>donnees/sauvegardes</code> (30 dernières copies).
        Une sauvegarde contient toutes les sessions, les décisions et les codes d'équipe : gardez-la pour vous.
      </p>
      <a className="bouton inline-block" href="/api/v1/console/sauvegarde">Télécharger une sauvegarde maintenant</a>
      {liste.data && liste.data.sauvegardes.length > 0 && (
        <details>
          <summary className="cursor-pointer text-sm font-medium">Sauvegardes automatiques ({liste.data.sauvegardes.length})</summary>
          <ul className="mt-2 space-y-1 text-sm">
            {liste.data.sauvegardes.map((s) => (
              <li key={s.nom}><a className="lien" href={`/api/v1/console/sauvegardes/${encodeURIComponent(s.nom)}`}>{s.nom}</a>
                <span className="ml-2 text-slate-500">{fmt.entier(s.taille / 1024)} Ko</span></li>
            ))}
          </ul>
        </details>
      )}
      <div className="border-t border-slate-200 pt-4">
        <label className="etiquette" htmlFor="restauration">Restaurer une sauvegarde</label>
        <p className="mb-2 text-sm text-slate-600">
          Remplace la base actuelle (elle est d'abord sauvegardée). La partie reprend dans l'état de la sauvegarde, avec les mêmes codes d'équipe ;
          votre mot de passe de console reste celui de ce poste.
        </p>
        <input id="restauration" ref={fichier} type="file" accept=".sqlite,.db,application/octet-stream" className="text-sm"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f && confirm(`Restaurer « ${f.name} » ? La partie en cours sera remplacée par celle de la sauvegarde.`)) restaurer.mutate(f);
          }} />
        {restaurer.isPending && <p className="mt-2 text-sm text-slate-500">Restauration…</p>}
        {restaurer.isSuccess && <div className="mt-2"><Message type="succes">Sauvegarde restaurée.</Message></div>}
        {restaurer.error && <div className="mt-2"><Message type="erreur">{restaurer.error.message}</Message></div>}
      </div>
    </section>
  );
}
