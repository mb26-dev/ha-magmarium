/*
 * Magmarium translations for the cards.
 * The English text is the key; the language files in ./i18n/ map it to the translation.
 * Placeholders in braces ({n}, {name}) are filled in after the lookup.
 */

const SUPPORTED = ["de", "el", "es", "fr", "id", "is", "it", "ja", "pt", "ru", "th"];
const DICTS = { en: {} };
const LOADING = {};
let LANG = "en";
const LISTENERS = new Set();

/** the language of the Home Assistant user, reduced to one Magmarium knows (pt-BR -> pt) */
export function langOf(hass) {
  const raw = String((hass && ((hass.locale && hass.locale.language) || hass.language)) || "en").toLowerCase();
  const base = raw.split(/[-_]/)[0];
  return SUPPORTED.includes(base) ? base : "en";
}

/** translate an English text; vars fill the {placeholders} */
export function T(text, vars) {
  const dict = DICTS[LANG];
  let out = (dict && dict[text]) || text;
  if (vars) out = out.replace(/\{(\w+)\}/g, (m, k) => (vars[k] != null ? String(vars[k]) : m));
  return out;
}

/** singular or plural text by count; {n} is the count */
export function P(n, one, many, vars) {
  return T(n === 1 ? one : many, { n, ...(vars || {}) });
}

/** BCP 47 locale for dates and numbers */
export function locale() {
  return LANG === "en" ? "en-GB" : LANG;
}

export function currentLang() {
  return LANG;
}

/** called with no arguments when a language file has arrived */
export function onLanguage(fn) {
  LISTENERS.add(fn);
  return () => LISTENERS.delete(fn);
}

/** switch to the language of this Home Assistant user, loading its file once */
export function useLanguage(hass, version) {
  const lang = langOf(hass);
  if (lang === LANG && DICTS[lang]) return;
  if (DICTS[lang]) {
    LANG = lang;
    LISTENERS.forEach((fn) => fn());
    return;
  }
  if (LOADING[lang]) return;
  const url = new URL(`./i18n/${lang}.json?v=${encodeURIComponent(version || "")}`, import.meta.url).href;
  LOADING[lang] = fetch(url)
    .then((r) => (r.ok ? r.json() : {}))
    .catch(() => ({}))
    .then((dict) => {
      DICTS[lang] = dict && typeof dict === "object" ? dict : {};
      if (langOf(hass) === lang) {
        LANG = lang;
        LISTENERS.forEach((fn) => {
          try {
            fn();
          } catch (_e) {
            /* a card that is gone */
          }
        });
      }
    });
}
