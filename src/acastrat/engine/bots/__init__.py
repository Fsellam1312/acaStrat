"""M12 — Bots concurrents (entreprises virtuelles).

Un bot n'importe que `engine.vues` (ensemble d'information 𝓘_{f,t} et règles publiques) et ses propres
modules : il ne peut pas lire l'état du moteur (`09-architecture.md` §3).
"""

from .bot import ConfigBot, DecisionBot, decider, engagements
from .simples import aleatoire, reconduction
from .strategie import ARCHETYPES, NIVEAUX, deduire_archetype

__all__ = ["ARCHETYPES", "NIVEAUX", "ConfigBot", "DecisionBot", "aleatoire", "decider", "deduire_archetype", "engagements", "reconduction"]
