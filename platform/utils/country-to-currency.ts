/**
 * Maps country name or ISO code to currency code.
 * Returns lowercase currency code (e.g., "usd", "inr") to match API format.
 */

const COUNTRY_TO_CURRENCY: Record<string, string> = {
  // Major countries
  india: "inr",
  "united states": "usd",
  usa: "usd",
  us: "usd",
  "united kingdom": "gbp",
  uk: "gbp",
  canada: "cad",
  australia: "aud",
  "new zealand": "nzd",
  japan: "jpy",
  china: "cny",
  "south korea": "krw",
  singapore: "sgd",
  "hong kong": "hkd",
  switzerland: "chf",
  sweden: "sek",
  norway: "nok",
  denmark: "dkk",
  "south africa": "zar",
  "united arab emirates": "aed",
  uae: "aed",
  "saudi arabia": "sar",
  thailand: "thb",
  indonesia: "idr",
  malaysia: "myr",
  philippines: "php",
  vietnam: "vnd",
  poland: "pln",
  turkey: "try",
  "czech republic": "czk",
  hungary: "huf",
  israel: "ils",
  chile: "clp",
  brazil: "brl",
  mexico: "mxn",
  // European Union countries
  germany: "eur",
  france: "eur",
  italy: "eur",
  spain: "eur",
  netherlands: "eur",
  belgium: "eur",
  austria: "eur",
  portugal: "eur",
  greece: "eur",
  ireland: "eur",
  finland: "eur",
};

const ISO_COUNTRY_TO_CURRENCY: Record<string, string> = {
  IN: "inr",
  US: "usd",
  GB: "gbp",
  CA: "cad",
  AU: "aud",
  NZ: "nzd",
  JP: "jpy",
  CN: "cny",
  KR: "krw",
  SG: "sgd",
  HK: "hkd",
  CH: "chf",
  SE: "sek",
  NO: "nok",
  DK: "dkk",
  ZA: "zar",
  AE: "aed",
  SA: "sar",
  TH: "thb",
  ID: "idr",
  MY: "myr",
  PH: "php",
  VN: "vnd",
  PL: "pln",
  TR: "try",
  CZ: "czk",
  HU: "huf",
  IL: "ils",
  CL: "clp",
  BR: "brl",
  MX: "mxn",
  // EU countries
  DE: "eur",
  FR: "eur",
  IT: "eur",
  ES: "eur",
  NL: "eur",
  BE: "eur",
  AT: "eur",
  PT: "eur",
  GR: "eur",
  IE: "eur",
  FI: "eur",
};

/**
 * Get currency code from country name or ISO code.
 * @param country - Country name (e.g., "India", "United States") or ISO code (e.g., "IN", "US")
 * @returns Currency code in lowercase (e.g., "inr", "usd"). Defaults to "usd" if country not found.
 */
export function getCurrencyFromCountry(
  country: string | null | undefined
): string {
  if (!country) return "usd";

  const countryLower = country.trim().toLowerCase();

  // Try ISO code first (2-letter codes)
  if (countryLower.length === 2) {
    const currency = ISO_COUNTRY_TO_CURRENCY[countryLower.toUpperCase()];
    if (currency) return currency;
  }

  // Try country name mapping
  const currency = COUNTRY_TO_CURRENCY[countryLower];
  if (currency) return currency;

  // Default to USD
  return "usd";
}

