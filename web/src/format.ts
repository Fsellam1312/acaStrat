// Nombres et montants au format français (1 234,5 €).

const euros0 = new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR", maximumFractionDigits: 0 });
const euros2 = new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR", minimumFractionDigits: 2, maximumFractionDigits: 2 });
const entier = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 });
const decimal = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 2 });
const pourcent = new Intl.NumberFormat("fr-FR", { style: "percent", minimumFractionDigits: 1, maximumFractionDigits: 1 });

const absent = "—";
// `+ 0` transforme −0 en 0 ; un montant qui s'arrondit à zéro s'affiche « 0 € », jamais « −0 € ».
const garde = (f: (x: number) => string) => (x: number | null | undefined) =>
  (x == null || Number.isNaN(x) ? absent : f(x + 0).replace(/^[-−](0(?:[,.]0+)?)(?!\d)/, "$1"));

export const fmt = {
  euros: garde((x) => euros0.format(x)),
  prix: garde((x) => euros2.format(x)),
  entier: garde((x) => entier.format(x)),
  decimal: garde((x) => decimal.format(x)),
  pourcent: garde((x) => pourcent.format(x)),
};

export const STATUTS: Record<string, string> = {
  ouverte: "Décisions ouvertes",
  calcul: "Simulation en cours",
  simulee: "Résultats en préparation",
  terminee: "Partie terminée",
};
