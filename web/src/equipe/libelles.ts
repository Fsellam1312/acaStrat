// Libellés français des identifiants du moteur (repli : l'identifiant lui-même).

const LIBELLES: Record<string, string> = {
  // segments
  grand_public: "Grand public",
  etudiants: "Étudiants",
  independants: "Indépendants",
  pme: "PME",
  grands_comptes: "Grands comptes",
  pionniers: "Pionniers",
  startups: "Start-up",
  equipes_entreprise: "Équipes d'entreprise",
  // médias
  traditionnels: "Médias traditionnels",
  evenements: "Événements",
  digital_payant: "Digital payant",
  contenus: "Contenus",
  rp_influence: "RP et influence",
  // axes de la carte perceptuelle
  accessibilite: "Accessibilité",
  puissance: "Puissance",
  confiance: "Confiance",
  autonomie: "Autonomie",
  maitrise: "Maîtrise",
  // initiatives
  certification_securite: "Certification sécurité",
  communaute_dev: "Communauté de développeurs",
  education: "Éducation",
  grand_evenement: "Grand événement",
  offre_essai: "Offre d'essai",
  partenaires: "Programme partenaires",
  reussite_client: "Réussite client",
  // indicateurs du journal
  ventes: "Ventes (sièges)",
  part_valeur: "Part de marché en valeur",
  part_volume: "Part de marché en volume",
  contribution_nette: "Contribution nette (division)",
  // catégories d'engagement (budget)
  media: "Publicité : achat d'espace",
  recherche_pub: "Publicité : recherche publicitaire",
  force_commerciale: "Force commerciale : salaires",
  recrutement: "Force commerciale : recrutements et départs",
  budget_app: "Canal magasins d'applications",
  budget_direct: "Canal direct",
  initiative: "Initiatives",
  etude: "Études de marché",
  rd: "R&D : développement",
  faisabilite: "R&D : études de faisabilité",
};

export const libelle = (id: string) => LIBELLES[id] ?? id;

export const UNITES: Record<string, string> = { indice: "", k_tokens: "k tokens", pourcent: "%", nombre: "" };
