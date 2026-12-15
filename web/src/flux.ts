// Flux d'événements serveur (SSE) : le serveur signale un changement, l'interface relit l'API concernée.
// En cas de coupure, le navigateur se reconnecte seul ; l'interrogation périodique reste le filet de sécurité.

import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";

type Message = { type: string; entreprise?: string; version?: number };

export function useFlux(racine: "equipe" | "console"): boolean {
  const client = useQueryClient();
  const [connecte, setConnecte] = useState(false);
  useEffect(() => {
    if (typeof EventSource === "undefined") return;
    const source = new EventSource("/api/v1/flux");
    source.onopen = () => setConnecte(true);
    source.onerror = () => setConnecte(false);
    source.onmessage = (e) => {
      let m: Message;
      try { m = JSON.parse(e.data); } catch { return; }
      if (racine === "console") {
        // Les brouillons changent souvent (enregistrement automatique) : seul le tableau des équipes est relu.
        const cle = m.type === "brouillon" ? ["console", "etat"] : m.type === "actions" ? ["console", "actions"] : ["console"];
        client.invalidateQueries({ queryKey: cle });
      } else if (m.type === "brouillon" || m.type === "formulaire") {
        client.invalidateQueries({ queryKey: ["equipe", "formulaire"] });
      } else {
        client.invalidateQueries({ queryKey: ["equipe"] });
      }
    };
    return () => source.close();
  }, [client, racine]);
  return connecte;
}
