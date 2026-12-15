// Contenu d'un rapport d'équipe (outils/equipes.py : contenu_equipe). Montants des comptes en centimes ;
// actualités, études, décomposition et écarts en euros.

export type Ligne = Record<string, unknown>;
export type Etude = { type: string; nom: string; marche: string; periode: number; renforce: boolean; sans_objet: boolean; n?: number;
  tableaux: Record<string, Ligne[]> };

export type MarqueActu = { marque: string; nom: string; entreprise: string; prix: number; attributs: Record<string, number>; sieges: number;
  valeur: number; part_volume: number; part_valeur: number; nouvelle: boolean; modifiee: boolean };

export type Evenement = { id?: string; code?: string; libelle?: string; periode_annonce?: number; periode_effet?: number; [k: string]: unknown };

export type Actualites = {
  periode: number;
  environnement: { inflation: number; ipc: number; croissance_pib: number; croissance_pib_suivante: number;
    prix_calcul: Record<string, number>; prix_calcul_suivant: Record<string, number>; evenements: Evenement[]; non_conformes: Record<string, unknown> };
  marches: Record<string, { taille_sieges: number; taille_valeur: number; marques: MarqueActu[] }>;
  entreprises: { entreprise: string; nom?: string; chiffre_affaires: number; contribution_nette: number; indice: number;
    composantes: Record<string, number> }[];
  lancements: unknown[];
  retraits: unknown[];
};

export type Comptes = Record<string, number>;
export type Projet = { id: string; nom: string; marche: string; attributs: Record<string, number>; intensite_visee: number | null;
  intensite_base: number | null; depense: number; statut: string; periode_creation: number; periode_achevement: number | null };

export type RapportEntreprise = {
  periode: number;
  comptes: { par_marque: Record<string, Comptes>; par_marche: Record<string, Comptes>; division: Comptes };
  budget_courant: number;
  budget_suivant: number;
  prets: Record<string, unknown>[];
  ventes_canal: Record<string, Record<string, number>>;
  ventes_perdues: Record<string, number>;
  capacite: {
    plafond: Record<string, number>; intensite: Record<string, number>; sieges_servis: Record<string, number>;
    cout_unitaire: Record<string, number>; cout_unitaire_estime: Record<string, number>; couts: Record<string, Record<string, number>>;
    parc: Record<string, { capacite: number; valeur: number; periode_achat: number; opex: number }[]>;
    utilisation_parc: Record<string, number>; investissement: Record<string, unknown>;
  };
  projets: Projet[];
  faisabilites: Record<string, Record<string, unknown>>;
  estimations: Record<string, Record<string, unknown>>;
  force_commerciale: { effectifs: Record<string, Record<string, number>>; mouvements: Record<string, Record<string, number>>;
    productivite: Record<string, number>; prix_nets: Record<string, Record<string, number>> };
  decisions: { formulaires: Record<string, any>; engagements: unknown[] } | null;
  validations: { budget: number; engagements_avant: number; engagements_apres: number; decisions_par_defaut: boolean;
    ecretages: { marque: string; demande: number; applique: number; motif: string }[];
    coupes: { categorie: string; ref: string | null; montant: number }[]; depassement_force_commerciale: number } | null;
};

export type Variation = { avant: number; herite: number; decisions: number; concurrents: number; environnement: number; apres: number };

export type Rapport = {
  entreprise: string;
  periode: number;
  actualites: Actualites;
  rapport: RapportEntreprise;
  etudes: Etude[];
  decomposition: { periode: number; indicateurs: Record<string, Variation> } | null;
  ecarts: {
    par_marque: Record<string, { variation: number; effets: Record<string, number> }>;
    division: { variation_contribution_nette: number; effets_marques: number; autres_lignes: Record<string, number> };
  } | null;
  coach: { actif: boolean; affiches: { id: string; gravite: string; texte: string; lien: string }[] };
  journal: { previsions: { indicateur: string; marque?: string; valeur: number; intervalle?: [number, number]; realise: number;
    erreur_relative: number; dans_intervalle?: boolean }[]; mape: number; biais: number; couverture: number | null } | null;
};

export type Regles = {
  marches: Record<string, { nom: string; segments: string[]; axes_carte: string[]; attributs: Record<string, { nom: string; plage: [number, number]; unite: string | null }> }>;
  etudes: Record<string, string>;
  entreprises: Record<string, string>;
};

/** Aides de lecture partagées par les sections (noms, appartenance des marques). */
export type Contexte = {
  entreprise: string;
  entreprises: string[];
  nomMarque: (id: string) => string;
  nomEntreprise: (id: string) => string;
  nomMarche: (id: string) => string;
  nomAttribut: (id: string) => string;
  entrepriseDe: (marque: string) => string | undefined;
  estANous: (marque: string) => boolean;
};
