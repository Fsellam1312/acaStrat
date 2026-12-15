"""Exceptions du moteur. Les messages sont en français et destinés à être affichés."""


class ErreurMoteur(Exception):
    """Classe de base des erreurs du moteur."""


class ErreurRegistre(ErreurMoteur):
    """Registre des paramètres invalide (classe, bornes, statut, structure)."""


class ValeurManquante(ErreurRegistre):
    """Un paramètre nécessaire n'a pas de valeur (à fixer par le scénario)."""


class ErreurScenario(ErreurMoteur):
    """Scénario invalide ou incompatible avec le registre."""


class ErreurDecision(ErreurMoteur):
    """Jeu de décisions invalide. `chemin` désigne le champ fautif."""

    def __init__(self, chemin: str, message: str, details: dict | None = None):
        super().__init__(f"{chemin} : {message}")
        self.chemin = chemin
        self.message = message
        self.details = dict(details or {})  # données affichées par le formulaire (prix minimal…)


class ErreurPipeline(ErreurMoteur):
    """Violation des règles d'exécution : ordre, lecture interdite, écrivain non propriétaire."""


class ErreurComptable(ErreurMoteur):
    """Écriture comptable invalide ou grand livre déséquilibré."""
