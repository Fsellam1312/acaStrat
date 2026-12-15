// Guide de l'équipe : règles et mode d'emploi en une page, consultable sans connexion (/guide) et imprimable.
import type { ReactNode } from "react";

export function Partie({ titre, children, coupable = false }: { titre: string; children: ReactNode; coupable?: boolean }) {
  return (
    <section className={`${coupable ? "" : "break-inside-avoid"} space-y-2`}>
      <h2 className="text-base font-semibold degrade w-fit">{titre}</h2>
      <div className="space-y-2 text-sm leading-relaxed text-slate-700">{children}</div>
    </section>
  );
}

const ONGLETS_DECISION: [string, ReactNode][] = [
  ["Marques et publicité", <>Prix annuel par siège (±30 % au plus d'une période à l'autre, sauf lancement ou modification ; un prix plancher interdit la vente à perte). Plan de capacité : les sièges que vous prévoyez de servir ; au-delà de 1,2 fois le plan, les ventes sont perdues, et une capacité inutilisée coûte. Budget publicitaire, segments ciblés, médias, et objectifs de positionnement (2 attributs au plus).</>],
  ["Force commerciale", <>Commerciaux (équivalents temps plein) sur les canaux Grands comptes et Intégrateurs ; budgets des canaux Magasins d'applications et Direct. Recruter prend du temps : un nouveau commercial monte en puissance progressivement.</>],
  ["Capacité", <>Achat d'un parc GPU propre : moins cher que le cloud réservé s'il est bien utilisé, mais une nouvelle génération de GPU peut le rendre obsolète. Financé hors budget marketing (dans la limite d'un plafond) et jamais reconduit. Ordre de priorité entre vos marques si la capacité manque.</>],
  ["R&D", <>Projets de nouvelles versions (attributs visés). Le budget nécessaire est inconnu : une étude de faisabilité (100 000 €) le donne exactement la période suivante ; l'estimation immédiate est gratuite mais optimiste.</>],
  ["Portefeuille", <>Lancer une marque ou modifier une marque existante (il faut un projet R&D achevé sur ce marché), ou retirer une marque (le retrait a un coût).</>],
  ["Études", <>14 études par marché, livrées avec les résultats de la période. Elles sont mesurées sur un échantillon : leurs chiffres ont une marge d'erreur (visible au survol). Sans études, vous décidez à l'aveugle.</>],
  ["Initiatives", <>Actions ponctuelles : éducation, grand événement, certification sécurité, offre d'essai, communauté de développeurs, programme partenaires, réussite client.</>],
  ["Journal", <>Facultatif : vos prévisions chiffrées (ventes, part de marché…), comparées au réalisé la période suivante. Le meilleur moyen de comprendre le marché.</>],
];

export function Guide() {
  return (
    <div className="min-h-screen">
      <main className="carte mx-auto my-4 max-w-4xl space-y-6 !p-5 sm:my-8 sm:!p-8 print:my-0 print:border-0 print:!p-0">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4">
          <div className="flex items-center gap-3">
            <span className="logo">acaStrat</span>
            <h1 className="text-xl font-semibold text-slate-900">Guide de l'équipe</h1>
          </div>
          <div className="flex gap-2 print:hidden">
            <button className="bouton-secondaire" onClick={() => window.print()}>Imprimer</button>
            <a className="bouton" href="/">Retour au jeu</a>
          </div>
        </header>

        <Partie titre="Le jeu en bref">
          <p>
            Votre équipe dirige une entreprise qui vend des <strong>assistants d'intelligence artificielle sur abonnement</strong> (prix annuel par
            siège). Deux marchés : <strong>Dialoq</strong>, les assistants conversationnels, marché établi à cinq segments de clients (grand public,
            étudiants, indépendants, PME, grands comptes) ; <strong>Codeq</strong>, les assistants de code, marché émergent (pionniers, start-up, équipes
            d'entreprise) : aucune marque au départ, il faut d'abord un projet R&D pour y entrer.
          </p>
          <p>
            Toutes les entreprises partent du même point. Certaines peuvent être pilotées par l'ordinateur : elles n'ont pas plus d'informations que
            vous. Une période correspond à une année.
          </p>
        </Partie>

        <Partie titre="Une période, pas à pas">
          <ol className="list-decimal space-y-1 pl-5">
            <li><strong>Lisez vos résultats</strong> (bouton « Résultats ») : synthèse, marchés, études commandées, analyse.</li>
            <li>
              <strong>Décidez</strong> dans les huit onglets de « Décisions ». Tout est <strong>enregistré automatiquement</strong> et partagé avec vos
              coéquipiers connectés avec le même code. Le serveur contrôle chaque saisie : une erreur s'affiche sous le champ et un point rouge
              marque l'onglet. Répartissez-vous les onglets : si deux personnes modifient en même temps, la seconde doit recharger.
            </li>
            <li>
              <strong>Remettez</strong> vos décisions (bouton « Remettre les décisions ») pour signaler à l'enseignant que vous avez terminé. À la clôture, le dernier état valide
              enregistré est joué, même s'il n'a pas été remis ; sans aucune saisie, les décisions de la période précédente sont reconduites.
            </li>
            <li>L'enseignant clôture la période, la simulation tourne, puis vos résultats apparaissent.</li>
          </ol>
        </Partie>

        <Partie titre="Le budget">
          <ul className="list-disc space-y-1 pl-5">
            <li>
              Votre budget d'une période vaut <strong>20 % de votre contribution nette</strong> de la période précédente (avec un plancher et un
              plafond). Être rentable aujourd'hui, c'est avoir des moyens demain.
            </li>
            <li>Le panneau « Budget » montre en direct ce qui reste. <strong>Un budget non dépensé est perdu</strong> : il n'y a pas d'épargne.</li>
            <li>
              Si vous dépassez, les dépenses sont <strong>réduites automatiquement</strong>, en commençant par la publicité. La force commerciale n'est
              jamais coupée. L'achat d'un parc GPU est financé à part, dans la limite d'un plafond d'investissement.
            </li>
            <li>L'enseignant peut accorder des prêts : ils s'ajoutent aussitôt à votre budget ; intérêts et remboursement pèsent ensuite.</li>
          </ul>
        </Partie>

        <Partie titre="Les décisions, onglet par onglet">
          <dl className="grid gap-x-4 gap-y-2 sm:grid-cols-[11rem_1fr]">
            {ONGLETS_DECISION.map(([onglet, texte]) => (
              <div key={onglet} className="contents">
                <dt className="font-semibold text-slate-900">{onglet}</dt>
                <dd>{texte}</dd>
              </div>
            ))}
          </dl>
        </Partie>

        <Partie titre="Le classement : l'indice de performance">
          <p>Il vaut 1 000 pour une entreprise moyenne au départ et combine quatre critères, tous publiés :</p>
          <ul className="list-disc space-y-1 pl-5">
            <li><strong>45 % contribution nette</strong> moyenne depuis le début : la rentabilité.</li>
            <li><strong>20 % part de marché en valeur</strong>, tous marchés confondus.</li>
            <li><strong>20 % croissance</strong> du chiffre d'affaires.</li>
            <li><strong>15 % renouvellement</strong> : la part du chiffre d'affaires réalisée par des marques lancées ou modifiées depuis moins de 3 périodes.</li>
          </ul>
          <p>
            À la dernière période, couper la publicité, les commerciaux ou la R&D ne rapporte rien : pour l'indice final, ces dépenses sont remplacées
            par leur moyenne des périodes précédentes.
          </p>
        </Partie>

        <Partie titre="Lire ses résultats">
          <p>
            <strong>Synthèse</strong> : chiffres clés, conseils du coach, classement. <strong>Marchés</strong> : environnement, taille des marchés,
            prix et parts de toutes les marques. <strong>Études</strong> : les études que vous avez commandées. <strong>Comptes</strong> : compte de
            résultat et budget. <strong>Opérations</strong> et <strong>R&D</strong> : capacité, ventes par canal, projets. <strong>Analyse</strong> :
            pourquoi vos résultats ont changé (élan du passé, vos décisions, concurrents, environnement). <strong>Tendances</strong> : l'évolution
            depuis le début. Tout se télécharge en Excel.
          </p>
        </Partie>

        <Partie titre="Pour bien commencer">
          <ul className="list-disc space-y-1 pl-5">
            <li>Si la partie commence par une période d'entraînement (bandeau orange), essayez tout sans crainte : elle ne compte pas, puis tout repart de zéro avec le même code.</li>
            <li>Lisez l'onglet « Marchés » des résultats de la période 0 : qui vend quoi, à quel prix.</li>
            <li>Commandez deux ou trois études sur Dialoq dès la période 1, par exemple l'enquête consommateurs (E1) et les échelles sémantiques (E5) ou la carte perceptuelle (E6).</li>
            <li>Ne changez pas tout à la fois : vous ne saurez plus ce qui a marché. L'onglet « Analyse » vous aidera.</li>
            <li>Pensez au coup d'après : la R&D et le repositionnement prennent plusieurs périodes.</li>
          </ul>
        </Partie>
      </main>
    </div>
  );
}
