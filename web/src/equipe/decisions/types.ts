// Formats échangés avec le serveur pour les décisions d'une équipe (moteur : decisions/schema.py).

export type Repartition = Record<string, number>;
export type Objectif = { dimension: string; cible: number };

export type Mix = {
  prix: number | null;
  plan_capacite: number;
  pub: { budget: number; part_recherche: number; segments: Repartition; medias: Repartition };
  objectifs_perceptuels: Objectif[];
};
export type ForceCommerciale = { etp_grands_comptes: number; etp_integrateurs: number; budget_app: number; budget_direct: number };
export type ProjetRD = {
  projet: string;
  nouveau?: boolean;
  nom?: string;
  marche?: string;
  x?: Record<string, number | null>;
  intensite_visee?: number | "minimale" | null;
  budget: number;
  faisabilite?: boolean;
  abandon?: boolean;
};
export type Operation = { action: "lancer" | "modifier" | "retirer" | "maintenir"; marque?: string; projet?: string; nom?: string; marche?: string };
export type Etude = { type: string; marche: string; renforce: boolean };
export type Initiative = { type: string; marque: string };

export type JeuDecisions = {
  entreprise: string;
  mix: Record<string, Mix>;
  force_commerciale: Record<string, ForceCommerciale>;
  capacite: { achat_parc_uc: number; priorite: string[] };
  rd: ProjetRD[];
  estimations_immediates: string[];
  portefeuille: Operation[];
  etudes: Etude[];
  initiatives: Initiative[];
};

export type Prevision = { indicateur: string; marque?: string; valeur: number | null; intervalle?: [number, number] };
export type Journal = { previsions: Prevision[] } | null;

export type Attribut = { nom: string; plage: [number, number]; unite: string | null };
export type ReglesMarche = { nom: string; segments: string[]; axes_carte: string[]; attributs: Record<string, Attribut> };
export type Projet = { id: string; nom: string; marche: string; depense: number; attributs: Record<string, number>;
  periode_creation: number; periode_achevement: number | null };

export type Aide = {
  entreprise: string;
  nom_entreprise: string;
  periode: number;
  budget: number;
  variation_max: number;
  ipc: number;
  facteur_renforce: number;
  marques: { id: string; marche: string; nom: string; prix_precedent: number | null; prix_minimal: number | null;
    effectifs: Record<string, number> }[];
  prochaines_marques: Record<string, string>;
  prochains_projets: Record<string, string[]>;
  projets_en_cours: Projet[];
  projets_acheves: Projet[];
  etudes: { type: string; nom: string; marche: string; prix: number; renforcable: boolean }[];
  initiatives: { type: string; cout: string }[];
  defaut: JeuDecisions;
  regles: {
    marches: Record<string, ReglesMarche>;
    categories_media: string[];
    part_recherche_max: number;
    max_initiatives: number;
    max_dimensions_objectif: number;
    max_projets_actifs: number;
    max_estimations: number;
    cout_faisabilite: number;
  };
};

export type Formulaire = {
  periode: number;
  modifiable: boolean;
  aide: Aide;
  decisions: JeuDecisions;
  journal: Journal;
  version: number;
  soumis: boolean;
  auteur: string | null;
  modifie_le: string | null;
  /** Prêts accordés par l'animateur pour cette période (déjà inclus dans le budget). */
  prets?: { montant: number; taux: number; duree: number }[];
};

export type Validation = {
  budget: number;
  engagements_avant: number;
  engagements_apres: number;
  ecretages: { marque: string; demande: number; applique: number; motif: string }[];
  coupes: { categorie: string; ref: string | null; montant: number }[];
  depassement_force_commerciale: number;
  engagements: Record<string, number>;
};
export type ResultatVerification = { ok: boolean; erreur: { chemin: string; message: string; details: Record<string, unknown> } | null;
  validation: Validation | null };
