import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

// Chemin de l'erreur signalée par le contrôle du serveur (ex. « mix.F1-D-01.pub.segments ») :
// les champs dont le chemin est concerné sont encadrés en rouge.
export const ErreurContexte = createContext<string | null>(null);
// Formulaire en lecture seule (période clôturée).
export const LectureSeule = createContext(false);

export function useEnErreur(chemin?: string) {
  const erreur = useContext(ErreurContexte);
  if (!chemin || !erreur) return false;
  return erreur === chemin || chemin.startsWith(erreur + ".") || chemin.startsWith(erreur + "[");
}

const texteNombre = (x: number | null, echelle: number) => {
  if (x == null || Number.isNaN(x)) return "";
  const v = Math.round(x * echelle * 1e6) / 1e6;
  return v.toLocaleString("fr-FR", { maximumFractionDigits: 6 }).replace(/ | /g, " ");
};

export function lireNombre(texte: string): number | null {
  const t = texte.replace(/[\s  €%]/g, "").replace(",", ".");
  if (t === "" || t === "-") return null;
  const x = Number(t);
  return Number.isFinite(x) ? x : NaN;
}

/** Saisie numérique au format français (« 1 234,5 ») ; `echelle` 100 pour une part saisie en pourcentage. */
export function ChampNombre({ valeur, onChange, chemin, entier = false, echelle = 1, suffixe, largeur = "w-32", placeholder, desactive }: {
  valeur: number | null | undefined;
  onChange: (x: number | null) => void;
  chemin?: string;
  entier?: boolean;
  echelle?: number;
  suffixe?: string;
  largeur?: string;
  placeholder?: string;
  desactive?: boolean;
}) {
  const lecture = useContext(LectureSeule);
  const enErreur = useEnErreur(chemin);
  const [texte, setTexte] = useState(texteNombre(valeur ?? null, echelle));
  const [focus, setFocus] = useState(false);
  useEffect(() => {
    if (!focus) setTexte(texteNombre(valeur ?? null, echelle));
  }, [valeur, echelle, focus]);
  const x = lireNombre(texte);
  const invalide = (x !== null && Number.isNaN(x)) || (entier && x !== null && !Number.isInteger(x));
  return (
    <span className={`inline-flex items-center gap-1 ${largeur}`}>
      <input
        inputMode="decimal"
        className={`champ !py-1.5 text-right tabular-nums ${invalide || enErreur ? "!border-red-400 !ring-red-100 bg-red-50" : ""}`}
        value={texte}
        placeholder={placeholder}
        disabled={lecture || desactive}
        onFocus={() => setFocus(true)}
        onBlur={() => { setFocus(false); setTexte(texteNombre(valeur ?? null, echelle)); }}
        onChange={(e) => {
          setTexte(e.target.value);
          const v = lireNombre(e.target.value);
          if (v === null) onChange(null);
          else if (!Number.isNaN(v) && (!entier || Number.isInteger(v))) onChange(v / echelle);
        }}
      />
      {suffixe && <span className="shrink-0 text-xs text-slate-500">{suffixe}</span>}
    </span>
  );
}

export function Case({ valeur, onChange, libelle, chemin, desactive }: {
  valeur: boolean; onChange: (b: boolean) => void; libelle?: ReactNode; chemin?: string; desactive?: boolean;
}) {
  const lecture = useContext(LectureSeule);
  const enErreur = useEnErreur(chemin);
  return (
    <label className={`inline-flex items-center gap-2 text-sm ${enErreur ? "rounded bg-red-50 px-1 text-red-800" : ""}`}>
      <input type="checkbox" className="h-4 w-4 accent-accent-600" checked={valeur} disabled={lecture || desactive}
        onChange={(e) => onChange(e.target.checked)} />
      {libelle}
    </label>
  );
}

export function Choix({ valeur, onChange, options, chemin, vide, largeur = "w-48" }: {
  valeur: string; onChange: (v: string) => void; options: [string, string][]; chemin?: string; vide?: string; largeur?: string;
}) {
  const lecture = useContext(LectureSeule);
  const enErreur = useEnErreur(chemin);
  return (
    <select className={`champ !py-1.5 ${largeur} ${enErreur ? "!border-red-400 bg-red-50" : ""}`} value={valeur} disabled={lecture}
      onChange={(e) => onChange(e.target.value)}>
      {vide !== undefined && <option value="">{vide}</option>}
      {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
    </select>
  );
}

export function Texte({ valeur, onChange, chemin, placeholder, largeur = "w-48" }: {
  valeur: string; onChange: (v: string) => void; chemin?: string; placeholder?: string; largeur?: string;
}) {
  const lecture = useContext(LectureSeule);
  const enErreur = useEnErreur(chemin);
  return (
    <input className={`champ !py-1.5 ${largeur} ${enErreur ? "!border-red-400 bg-red-50" : ""}`} value={valeur} placeholder={placeholder}
      disabled={lecture} maxLength={40} onChange={(e) => onChange(e.target.value)} />
  );
}

export function Note({ children }: { children: ReactNode }) {
  return <p className="text-xs leading-relaxed text-slate-500">{children}</p>;
}

export function BoutonLien({ onClick, children, desactive }: { onClick: () => void; children: ReactNode; desactive?: boolean }) {
  const lecture = useContext(LectureSeule);
  return (
    <button type="button" disabled={lecture || desactive} onClick={onClick}
      className="text-sm font-medium text-accent-700 hover:underline disabled:cursor-not-allowed disabled:text-slate-400 disabled:no-underline">
      {children}
    </button>
  );
}
