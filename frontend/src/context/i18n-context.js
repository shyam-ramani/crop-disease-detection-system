import { createContext, useContext } from "react";
import { translateKey } from "../i18n/translations.js";

export const I18nContext = createContext(null);

export function useI18n() {
  const ctx = useContext(I18nContext);
  if (!ctx) {
    return {
      language: "en",
      setLanguage: () => {},
      t: (key) => translateKey("en", key),
    };
  }
  return ctx;
}
