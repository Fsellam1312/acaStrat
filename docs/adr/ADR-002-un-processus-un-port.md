# ADR-002 — Un processus, un port : API, WebSocket (avec repli) et interface statique

- **Statut** : proposé (2026-12-14), à valider avec `09-architecture.md`.

## Contexte

Le déploiement doit tenir sur le PC de l'enseignant, démarrer d'un clic et traverser des réseaux de salle parfois filtrants. Il faut éviter d'avoir plusieurs services à lancer, plusieurs ports à ouvrir dans le pare-feu ou un serveur web séparé.

## Décision

- Un seul processus Uvicorn exécute FastAPI et sert l'API REST, le WebSocket `/ws` et les fichiers statiques de l'interface compilée, **sur un seul port**.
- Le temps réel passe par le WebSocket ; en cas d'échec, le client interroge le serveur toutes les 5 secondes, puis retente le WebSocket. Les messages temps réel sont des notifications ; les données passent toujours par l'API REST.

## Alternatives examinées

- **Serveur web séparé (Nginx) + API** : une configuration de plus, un service de plus sous Windows. Rejeté pour la V1, possible en V2 (mandataire inverse).
- **Événements serveur (SSE) au lieu du WebSocket** : plus simple, mais unidirectionnel et moins bien géré par certains mandataires. Le WebSocket avec repli couvre les deux cas.

## Conséquences

- Un seul port à ouvrir dans le pare-feu ; démarrage simple.
- Les calculs lourds ne doivent pas bloquer la boucle asynchrone : ils sont confiés à un pool de processus (ADR-009).
