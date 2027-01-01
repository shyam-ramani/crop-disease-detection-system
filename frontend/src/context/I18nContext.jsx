import { useCallback, useMemo, useState } from "react";
import { translateKey } from "../i18n/translations.js";
import { I18nContext } from "./i18n-context.js";

function readInitialLanguage() {
  if (typeof window === "undefined") return "en";
  try {
    const saved = window.localStorage.getItem("sch_preferred_language");
    if (saved === "en" || saved === "hi" || saved === "gu") {
      return saved;
    }
  } catch {
    // Ignore storage restriction
  }
  return "en";
}

export function I18nProvider({ children }) {
  const [language, setLanguageState] = useState(readInitialLanguage);

  const setLanguage = useCallback((nextLang) => {
    const normalized = nextLang === "hi" || nextLang === "gu" ? nextLang : "en";
    setLanguageState(normalized);
    if (typeof window !== "undefined") {
      try {
        window.localStorage.setItem("sch_preferred_language", normalized);
      } catch {
        // Ignore storage error
      }
    }
  }, []);

  const t = useCallback((key) => translateKey(language, key), [language]);

  const value = useMemo(() => ({ language, setLanguage, t }), [language, setLanguage, t]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}
