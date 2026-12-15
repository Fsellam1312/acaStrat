// Accès à l'API du serveur. Toute écriture porte l'en-tête X-Acastrat (protection contre les requêtes intersites).

export class ErreurApi extends Error {
  statut: number;
  details: unknown;
  constructor(statut: number, message: string, details: unknown) {
    super(message);
    this.statut = statut;
    this.details = details;
  }
}

async function appel<T>(methode: string, chemin: string, corps?: unknown): Promise<T> {
  const reponse = await fetch(chemin, {
    method: methode,
    credentials: "same-origin",
    headers: corps === undefined ? { "X-Acastrat": "1" } : { "X-Acastrat": "1", "Content-Type": "application/json" },
    body: corps === undefined ? undefined : JSON.stringify(corps),
  });
  const texte = await reponse.text();
  let donnees: { detail?: unknown; erreur?: unknown } | null = null;
  try {
    donnees = texte ? JSON.parse(texte) : null;
  } catch {
    // Réponse qui n'est pas du JSON (erreur interne du serveur, page d'erreur) : message lisible plutôt qu'une erreur de syntaxe.
    throw new ErreurApi(reponse.status, reponse.ok ? "réponse illisible du serveur" : `erreur du serveur (${reponse.status}) : réessayez ; si elle persiste, notez l'action faite et relancez acaStrat`, null);
  }
  if (!reponse.ok) {
    const detail = donnees?.detail;
    const message = typeof detail === "string" ? detail : Array.isArray(detail) ? "saisie invalide" : `erreur ${reponse.status}`;
    throw new ErreurApi(reponse.status, message, donnees?.erreur);
  }
  return donnees as T;
}

async function envoyerFichier<T>(chemin: string, fichier: Blob): Promise<T> {
  const reponse = await fetch(chemin, {
    method: "POST", credentials: "same-origin",
    headers: { "X-Acastrat": "1", "Content-Type": "application/octet-stream" }, body: fichier,
  });
  const donnees = await reponse.json().catch(() => null);
  if (!reponse.ok) throw new ErreurApi(reponse.status, typeof donnees?.detail === "string" ? donnees.detail : `erreur ${reponse.status}`, donnees?.erreur);
  return donnees as T;
}

export const api = {
  lire: <T,>(chemin: string) => appel<T>("GET", chemin),
  envoyer: <T,>(chemin: string, corps?: unknown) => appel<T>("POST", chemin, corps ?? {}),
  remplacer: <T,>(chemin: string, corps: unknown) => appel<T>("PUT", chemin, corps),
  supprimer: <T,>(chemin: string) => appel<T>("DELETE", chemin),
  envoyerFichier,
};
