// Fiche d'animation de l'enseignant : préparation, déroulé minuté d'une séance, geste de chaque période, questions
// fréquentes des équipes, leviers de la console, incidents et débriefing. Page /animation, imprimable.
// Elle ne contient aucun paramètre caché du jeu.
import type { ReactNode } from "react";
import { Partie } from "../equipe/Guide";

function Tableau({ entetes, lignes }: { entetes: string[]; lignes: ReactNode[][] }) {
  return (
    <table className="tableau !block overflow-x-auto sm:!table">
      <thead><tr>{entetes.map((e) => <th key={e}>{e}</th>)}</tr></thead>
      <tbody>
        {lignes.map((l, i) => <tr key={i} className="break-inside-avoid">{l.map((c, j) => <td key={j} className={`align-top ${j === 0 && l.length === 3 ? "whitespace-nowrap" : ""}`}>{c}</td>)}</tr>)}
      </tbody>
    </table>
  );
}

const Case = () => <span className="mr-2 inline-block size-3.5 translate-y-0.5 rounded border border-slate-400" />;

export function Animation() {
  return (
    <div className="min-h-screen">
      <main className="carte mx-auto my-4 max-w-4xl space-y-7 !p-5 sm:my-8 sm:!p-8 print:my-0 print:border-0 print:!p-0">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4">
          <div className="flex items-center gap-3">
            <span className="logo">acaStrat</span>
            <h1 className="text-xl font-semibold text-slate-900">Fiche d'animation de séance</h1>
          </div>
          <div className="flex gap-2 print:hidden">
            <button className="bouton-secondaire" onClick={() => window.print()}>Imprimer</button>
            <a className="bouton" href="/console">Console</a>
          </div>
        </header>

        <Partie titre="La veille ou 30 minutes avant">
          <ul className="space-y-1.5">
            <li><Case />PC de l'enseignant sur secteur, mise en veille désactivée (Paramètres, Alimentation).</li>
            <li><Case />Lancer <code>acaStrat.exe</code> : la fenêtre de texte reste ouverte toute la séance (la fermer arrête le jeu).</li>
            <li><Case />Console, onglet « Salle et réseau » : une adresse en 192.168…, 10… ou 172… ; ouvrir l'adresse de test depuis un autre appareil que ce poste (ordinateur ou téléphone) sur le même Wi-Fi ; page verte attendue. Sous Windows, « Autoriser acaStrat dans le pare-feu ».</li>
            <li><Case />Créer la session : scénario <code>classe-depart-identique</code>, nombre total de périodes pour tout le cours (6 à 8), <strong>période d'entraînement cochée</strong>. Le scénario compte 5 entreprises : au plus 5 équipes de 3 à 5 étudiants ; les places restantes vont aux bots (niveau « normal » pour commencer).</li>
            <li><Case />Préparer les codes d'équipe (onglet « Partie ») : un par équipe, sur un papier ou au tableau. Noter la graine affichée.</li>
            <li><Case />Ouvrir <code>/guide</code> sur un poste pour le montrer ; il est aussi lié depuis l'écran de connexion des étudiants.</li>
          </ul>
        </Partie>

        <Partie titre="Déroulé type d'une première séance de 3 heures" coupable>
          <Tableau entetes={["Horaire", "Étape", "Ce que fait l'enseignant"]} lignes={[
            ["0:00–0:15", "Connexion", "« Salle et réseau », « Afficher pour la projection » : adresse et QR code au mur (sur ordinateur : la taper dans la barre d'adresse, pas dans Google). Chaque équipe se connecte avec son code ; vérifier « Appareils connectés »."],
            ["0:15–0:25", "Présentation", "L'histoire (assistants d'IA, Dialoq établi, Codeq émergent), ce qui compte au classement (indice : 45 % contribution, 20 % part de marché, 20 % croissance, 15 % renouvellement), la règle du budget (20 % de la contribution, non dépensé = perdu)."],
            ["0:25–0:55", "Entraînement", "Consigne : « Changez un prix, répartissez votre publicité, commandez deux études, puis remettez. » Circuler, répondre aux questions."],
            ["0:55–1:05", "Bilan de l'entraînement", "Clôturer, publier, « Projeter le classement ». Montrer où lire : Synthèse, Marchés, Études. Puis « Terminer l'entraînement et lancer la vraie partie »."],
            ["1:05–1:45", "Période 1", "40 minutes : lire les résultats de départ, fixer une stratégie, décider."],
            ["1:45–2:20", "Période 2", "35 minutes."],
            ["2:20–2:50", "Période 3", "30 minutes : les équipes vont plus vite à chaque tour."],
            ["2:50–3:00", "Clôture de séance", "Classement projeté, deux ou trois questions de débriefing, annonce de la suite. La partie reprendra au prochain cours là où elle s'est arrêtée, avec les mêmes codes."],
          ]} />
          <p className="text-slate-500">Pour une séance plus courte, gardez l'entraînement et jouez une ou deux périodes : la première séance sert surtout à prendre l'outil en main.</p>
        </Partie>

        <Partie titre="Le geste de chaque période">
          <ol className="list-decimal space-y-1 pl-5">
            <li>Annoncer l'heure limite au tableau, et rappeler 5 minutes avant.</li>
            <li>Suivre « Décisions remises x / y » dans la console. Une équipe qui n'a pas remis n'est pas perdue : à la clôture, <strong>son dernier état valide enregistré est joué</strong>.</li>
            <li>À l'heure : « Clôturer et simuler » (quelques secondes). Facultatif : jeter un œil à « Résultats internes » (refus de brouillon, coupes budgétaires).</li>
            <li>« Publier les résultats » : les équipes les voient aussitôt.</li>
            <li>« Projeter le classement » 2 à 3 minutes : nommer la plus forte progression et demander à l'équipe ce qu'elle a fait. Échap pour revenir.</li>
          </ol>
          <p>Une erreur de saisie flagrante découverte avant publication ? « Rouvrir la période », l'équipe corrige, puis on reclôture. <strong>Après publication, on ne revient pas en arrière</strong> (sauf restauration d'une sauvegarde).</p>
        </Partie>

        <Partie titre="Questions fréquentes des équipes" coupable>
          <Tableau entetes={["Question", "Réponse"]} lignes={[
            ["« Notre budget a baissé. »", "Il vaut 20 % de la contribution nette de la période précédente : être rentable aujourd'hui finance demain."],
            ["« Mon prix est refusé. »", "Il ne peut varier que de ±30 % par période (sauf lancement ou modification) et ne peut pas descendre sous le prix minimal affiché sous le champ."],
            ["« On a vendu moins que prévu. »", "Section Capacité de l'équipe : ventes perdues par manque de capacité ? On sert au plus 1,2 fois le plan de capacité."],
            ["« Comment lancer un produit ? »", "Un projet R&D sur le marché visé ; quand il est achevé, la section Produits permet de lancer la marque. Sur Codeq, c'est la seule façon d'entrer."],
            ["« Un coéquipier a enregistré entre-temps. »", "Recharger. Conseiller de se répartir les sections : un rôle par personne (prix et communication, force de vente, R&D, marché et études)."],
            ["« Les bots trichent ? »", "Non : ils reçoivent exactement les mêmes informations que les équipes et décident avec les mêmes règles."],
            ["« Qu'est-ce qui marche ? »", "Ne pas répondre sur le fond. Renvoyer vers les études, l'analyse de la section Finances (pourquoi les résultats ont changé) et le coach du tableau de bord."],
          ]} />
          <p className="text-slate-500">Ne projetez jamais « Résultats internes » : ils montrent les valeurs exactes et le raisonnement des bots.</p>
        </Partie>

        <Partie titre="Vos leviers dans la console">
          <ul className="list-disc space-y-1 pl-5">
            <li><strong>Prêt</strong> (« Événements et prêts ») : pour une équipe en grande difficulté ; il s'ajoute aussitôt à son budget, intérêts et remboursement pèsent ensuite. À annoncer à toute la classe pour l'équité.</li>
            <li><strong>Événements</strong> : une réglementation sur la sécurité annoncée 2 périodes à l'avance (elle récompense ceux qui anticipent), un incident de sécurité, la montée des offres gratuites, une nouvelle génération de GPU, une récession… Un événement toutes les deux périodes au plus, et pas pendant l'entraînement.</li>
            <li><strong>Nouveau code</strong> : si une équipe a perdu le sien (les membres connectés devront se reconnecter).</li>
            <li><strong>Recommencer la partie…</strong> : remet tout au début de la période 1 avec les mêmes codes (une sauvegarde est faite avant).</li>
          </ul>
        </Partie>

        <Partie titre="Si quelque chose tourne mal" coupable>
          <Tableau entetes={["Problème", "Que faire"]} lignes={[
            ["Un appareil n'atteint pas l'adresse", "Même Wi-Fi que le PC (pas la 4G) ; adresse en http (pas https) avec le port ; pare-feu autorisé. Si aucun appareil ne passe : isolation des appareils, passer au routeur de voyage ou au point d'accès mobile de Windows (onglet « Salle et réseau »)."],
            ["La fenêtre de acaStrat a été fermée, le PC a planté", "Relancer acaStrat.exe : la partie reprend où elle en était, brouillons compris. Les équipes rechargent la page."],
            ["Une équipe ne voit pas ses résultats", "Recharger la page ; vérifier que la période est publiée (statut « Décisions ouvertes » de la période suivante)."],
            ["Une équipe s'est trompée de code", "Vérifier son nom d'entreprise en haut de l'écran ; « Nouveau code » si besoin."],
            ["Mauvaise clôture", "Avant publication : « Rouvrir la période », rien n'est perdu. Après publication : « Exports et sauvegardes », télécharger la sauvegarde automatique de la publication précédente puis la restaurer ; les équipes devront ressaisir leurs décisions de la période. D'où l'intérêt de vérifier avant de publier."],
          ]} />
        </Partie>

        <Partie titre="Fin de séance et débriefing">
          <ul className="list-disc space-y-1 pl-5">
            <li>« Exports et sauvegardes » : télécharger le classeur Excel de la partie et une sauvegarde (une sauvegarde automatique est faite à chaque publication).</li>
            <li>Au prochain cours : relancer acaStrat.exe, la session reprend ; les équipes gardent leur code.</li>
          </ul>
          <p>Questions de débriefing, à choisir selon ce que la séance a montré :</p>
          <ul className="list-disc space-y-1 pl-5">
            <li>« Quelle information vous a manqué ? Combien vous a-t-elle coûté ? »</li>
            <li>« Votre prix disait-il la même chose que votre produit ? »</li>
            <li>« Combien vous ont coûté vos erreurs de prévision de capacité, d'un côté et de l'autre ? »</li>
            <li>« Qu'avez-vous sacrifié cette année pour l'année suivante ? »</li>
            <li>« Quelle part de l'écart entre prévu et réalisé vient de vous, des concurrents, du marché ? » (section Finances, analyse)</li>
            <li>« Codeq : trop tôt, trop tard ou au bon moment ? Qu'est-ce qui le montrait ? »</li>
          </ul>
        </Partie>
      </main>
    </div>
  );
}
