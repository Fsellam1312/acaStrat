import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import "./styles.css";
import { Equipe } from "./equipe/Equipe";
import { Console } from "./console/Console";
import { Guide } from "./equipe/Guide";

const client = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: true } },
});

// Trois pages : l'interface des équipes (/), le guide de l'équipe (/guide, sans connexion)
// et la console de l'enseignant (/console, poste local).
const chemin = window.location.pathname;
const page = chemin.startsWith("/console") ? <Console /> : chemin.startsWith("/guide") ? <Guide /> : <Equipe />;

createRoot(document.getElementById("racine")!).render(
  <StrictMode>
    <QueryClientProvider client={client}>{page}</QueryClientProvider>
  </StrictMode>,
);
