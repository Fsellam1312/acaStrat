// Préparation de la salle : adresse et QR code à projeter, test du réseau depuis un autre appareil, pare-feu de Windows,
// appareils connectés. Le QR code est un SVG produit par le serveur à partir de l'adresse du poste.
import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { Chargement, Message } from "../commun";

type Adresse = { url: string; ip: string; nature: "locale" | "auto" | "publique"; qr: string };
type PareFeu = { systeme: string; applicable: boolean; nom: string; regle: boolean | null; message?: string };
type EtatSalle = {
  port: number;
  adresses: Adresse[];
  test: string[];
  presence: {
    appareils: number; par_equipe: Record<string, number>; vus_depuis_le_debut: number; flux_equipes: number;
    pings: { ip: string; appareil: string; il_y_a: number }[];
  };
  pare_feu: PareFeu;
};

function depuis(s: number): string {
  if (s < 60) return `il y a ${s} s`;
  if (s < 3600) return `il y a ${Math.round(s / 60)} min`;
  return `il y a ${Math.round(s / 3600)} h`;
}

function Qr({ svg, taille }: { svg: string; taille: string }) {
  // SVG généré par le serveur (segno) à partir de l'adresse du poste : aucun contenu saisi par un utilisateur.
  return <div className={`${taille} shrink-0 rounded-xl bg-white p-2 [&>svg]:h-full [&>svg]:w-full`} dangerouslySetInnerHTML={{ __html: svg }} />;
}

export function Salle({ equipes }: { equipes?: { entreprise: string; nom: string }[] }) {
  const salle = useQuery({ queryKey: ["console", "salle"], queryFn: () => api.lire<EtatSalle>("/api/v1/console/salle"), refetchInterval: 5000 });
  const [choix, setChoix] = useState(0);
  const [projection, setProjection] = useState(false);
  if (salle.isPending) return <Chargement />;
  if (salle.error) return <Message type="erreur">{salle.error.message}</Message>;
  const d = salle.data;
  const a = d.adresses[Math.min(choix, d.adresses.length - 1)];
  const nomEquipe = (f: string) => equipes?.find((e) => e.entreprise === f)?.nom ?? f;
  return (
    <div className="space-y-6">
      <section className="carte">
        <h2 className="titre-carte">Adresse à donner aux équipes</h2>
        {!a ? (
          <Message type="erreur">
            Ce poste n'a pas d'adresse sur un réseau local : connectez-le au Wi-Fi de la salle (ou activez le point d'accès mobile de Windows), puis rechargez la page.
          </Message>
        ) : (
          <div className="flex flex-col items-center gap-8 sm:flex-row">
            <Qr svg={a.qr} taille="h-48 w-48" />
            <div className="min-w-0 flex-1 space-y-3">
              <AdresseTapee url={a.url} className="text-3xl font-semibold" />
              <p className="text-sm text-slate-600">
                <strong className="text-slate-800">Sur ordinateur</strong>, les étudiants tapent cette adresse dans la <strong className="text-slate-800">barre d'adresse</strong> du navigateur (pas dans un moteur de recherche), avec le <span className="font-mono">:{d.port}</span>.{" "}
                <strong className="text-slate-800">Sur téléphone</strong>, ils peuvent aussi scanner le QR code. Puis ils saisissent le code de leur équipe.
              </p>
              {a.nature === "auto" && (
                <Message type="erreur">Adresse automatique (169.254…) : le poste n'a pas obtenu d'adresse du réseau. Les équipes ne pourront probablement pas se connecter.</Message>
              )}
              {d.adresses.length > 1 && (
                <div className="flex flex-wrap items-center gap-2 text-sm">
                  <span className="text-slate-600">Autres réseaux de ce poste :</span>
                  {d.adresses.map((x, i) => (
                    <button key={x.ip} onClick={() => setChoix(i)}
                      className={`rounded-md px-3 py-1 font-mono ${i === choix ? "bg-accent-600 text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200"}`}>
                      {x.ip}
                    </button>
                  ))}
                </div>
              )}
              <button className="bouton" onClick={() => setProjection(true)}>Afficher pour la projection</button>
            </div>
          </div>
        )}
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <TestReseau d={d} a={a} />
        <div className="space-y-6">
          <PareFeuCarte p={d.pare_feu} port={d.port} />
          <section className="carte">
            <h2 className="titre-carte">Appareils connectés</h2>
            <p className="text-3xl font-semibold tabular-nums text-slate-900">{d.presence.appareils}</p>
            <p className="text-sm text-slate-600">appareils vus depuis moins de 2 minutes (hors ce poste) ; {d.presence.flux_equipes} écran(s) d'équipe ouvert(s) en temps réel.</p>
            {Object.keys(d.presence.par_equipe).length > 0 && (
              <table className="tableau mt-3">
                <thead><tr><th>Équipe</th><th className="nombre">Appareils</th></tr></thead>
                <tbody>
                  {Object.entries(d.presence.par_equipe).map(([f, n]) => (
                    <tr key={f}><td>{nomEquipe(f)} <span className="text-slate-400">({f})</span></td><td className="nombre">{n}</td></tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        </div>
      </div>

      {projection && a && <Projection a={a} appareils={d.presence.appareils} fermer={() => setProjection(false)} />}
    </div>
  );
}

function TestReseau({ d, a }: { d: EtatSalle; a?: Adresse }) {
  const test = a ? `${a.url}test` : null;
  const reussi = d.presence.pings.length > 0;
  return (
    <section className="carte space-y-4">
      <h2 className="titre-carte">Test du réseau, depuis un autre appareil</h2>
      <ol className="list-decimal space-y-1 pl-5 text-sm text-slate-700">
        <li>Prenez un <strong>autre appareil que ce poste</strong> (ordinateur ou téléphone) et connectez-le au <strong>même Wi-Fi</strong> que les étudiants (pour un téléphone, pas en 4G ou 5G). Depuis ce poste, le test réussirait toujours : il ne passerait ni par le Wi-Fi ni par le pare-feu.</li>
        <li>Ouvrez l'adresse de test dans son navigateur : <span className="font-mono font-semibold">{test ?? "—"}</span></li>
        <li>Si la page affiche ✓, le réseau laisse passer les équipes : le test apparaît ici.</li>
      </ol>
      {reussi ? (
        <Message type="succes">
          Le réseau fonctionne : {d.presence.pings.slice(0, 3).map((p) => `${p.appareil} ${p.ip} (${depuis(p.il_y_a)})`).join(" ; ")}.
        </Message>
      ) : (
        <p className="text-sm text-slate-500">En attente d'un test…</p>
      )}
      <details className="text-sm text-slate-700" open={!reussi}>
        <summary className="cursor-pointer font-medium text-slate-900">L'appareil n'affiche rien ?</summary>
        <div className="mt-2 space-y-2">
          <p><strong>1. Pare-feu.</strong> Sous Windows, autorisez acaStrat (carte « Pare-feu de Windows »), puis réessayez.</p>
          <p><strong>2. Isolation des appareils.</strong> Beaucoup de Wi-Fi d'établissement ou « invités » empêchent les appareils de se voir entre eux, même connectés au même réseau. Le test échoue alors toujours. Solutions :</p>
          <ul className="list-disc space-y-1 pl-5">
            <li><strong>Plan A, routeur de voyage</strong> (environ 30 €) : branchez-le, connectez ce poste et les étudiants à son Wi-Fi. Le plus fiable.</li>
            <li><strong>Plan B, point d'accès mobile de Windows</strong> : Paramètres → Réseau et Internet → Point d'accès sans fil mobile. Limité à environ 8 appareils : un appareil par équipe.</li>
            <li><strong>Plan C, Wi-Fi de l'établissement</strong> : demandez au service informatique s'il isole les clients, et testez avant la séance.</li>
          </ul>
          <p><strong>3. Mauvaise adresse.</strong> Si ce poste a plusieurs réseaux (câble et Wi-Fi, machine virtuelle…), essayez les autres adresses proposées.</p>
        </div>
      </details>
    </section>
  );
}

function PareFeuCarte({ p, port }: { p: PareFeu; port: number }) {
  const client = useQueryClient();
  const creer = useMutation({
    mutationFn: () => api.envoyer<EtatSalle>("/api/v1/console/salle/pare-feu", {}),
    onSuccess: (s) => client.setQueryData(["console", "salle"], s),
  });
  const etat = creer.data?.pare_feu ?? p;
  return (
    <section className="carte space-y-3">
      <h2 className="titre-carte">Pare-feu de Windows</h2>
      {!etat.applicable ? (
        <p className="text-sm text-slate-600">Ce poste n'est pas sous Windows ({etat.systeme}) : vérifiez que les connexions entrantes sur le port {port} sont autorisées.</p>
      ) : etat.regle ? (
        <Message type="succes">Les connexions des équipes sont autorisées (règle « {etat.nom} »).</Message>
      ) : (
        <>
          <p className="text-sm text-slate-700">
            {etat.regle === false ? "Aucune règle n'autorise encore les équipes à joindre ce poste." : "L'état du pare-feu n'a pas pu être lu."}{" "}
            Windows va demander une autorisation d'administrateur, une seule fois : la règle reste ensuite en place.
          </p>
          {etat.message && <Message type="erreur">{etat.message}</Message>}
          <button className="bouton" disabled={creer.isPending} onClick={() => creer.mutate()}>
            {creer.isPending ? "En attente de l'autorisation de Windows…" : "Autoriser acaStrat dans le pare-feu"}
          </button>
        </>
      )}
      {creer.error && <Message type="erreur">{creer.error.message}</Message>}
    </section>
  );
}

// L'adresse telle qu'on la tape : sans la barre finale, le « http:// » estompé (les navigateurs l'ajoutent seuls),
// l'adresse et le port bien lisibles.
function AdresseTapee({ url, className = "" }: { url: string; className?: string }) {
  const sans = url.replace(/\/$/, "");
  const coupe = sans.indexOf("://") + 3;
  return (
    <p className={`font-mono text-slate-900 ${className}`}>
      <span className="text-slate-400">{sans.slice(0, coupe)}</span>{sans.slice(coupe)}
    </p>
  );
}

function Projection({ a, appareils, fermer }: { a: Adresse; appareils: number; fermer: () => void }) {
  useEffect(() => {
    const touche = (e: KeyboardEvent) => { if (e.key === "Escape") fermer(); };
    window.addEventListener("keydown", touche);
    return () => window.removeEventListener("keydown", touche);
  }, [fermer]);
  return (
    <div className="fixed inset-0 z-50 flex cursor-pointer flex-col items-center justify-center gap-8 bg-fond p-8" onClick={fermer}>
      <p className="text-4xl font-semibold text-slate-900">Rejoignez la partie acaStrat</p>
      <div className="flex w-full max-w-7xl flex-wrap items-center justify-center gap-x-16 gap-y-8">
        <div className="space-y-4 text-center">
          <p className="text-2xl text-slate-600">Sur ordinateur, tapez dans la <strong className="text-slate-900">barre d'adresse</strong> :</p>
          <AdresseTapee url={a.url} className="text-[clamp(2.5rem,6vw,6rem)] font-bold" />
        </div>
        <div className="flex flex-col items-center gap-3">
          <Qr svg={a.qr} taille="h-[32vh] w-[32vh]" />
          <p className="text-xl text-slate-600">ou scannez avec un téléphone</p>
        </div>
      </div>
      <p className="text-2xl text-slate-600">Puis saisissez le code de votre équipe · {appareils} appareil(s) connecté(s)</p>
      <p className="text-sm text-slate-400">Cliquez ou appuyez sur Échap pour revenir à la console.</p>
    </div>
  );
}
