import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import "./styles.css";
import { Equipe } from "./equipe/Equipe";
import { Console } from "./console/Console";

const client = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: true } },
});

// Deux espaces : l'interface des équipes (/) et la console de l'enseignant (/console, poste local).
const estConsole = window.location.pathname.startsWith("/console");

createRoot(document.getElementById("racine")!).render(
  <StrictMode>
    <QueryClientProvider client={client}>{estConsole ? <Console /> : <Equipe />}</QueryClientProvider>
  </StrictMode>,
);
