/**
 * Returns a human‑readable, relative time string for a past date,
 * e.g. "now", "5 minutes ago", "yesterday", "2 weeks ago", etc.
 *
 * @param {Date|number|string} input — a Date object, timestamp, or ISO date string
 * @param {string} [locale=navigator.language] — BCP‑47 locale identifier
 * @returns {string}
 */
export default function relativeTimeString(input: Date | number | string, locale = navigator.language) {
    const past = (input instanceof Date)
      ? input
      : new Date(input);
    const now = new Date();
    const deltaSeconds = Math.floor((now.getTime() - past.getTime()) / 1000);
  
    // 1) Under one minute → “now”
    if (deltaSeconds < 60) {
      return "now".toLowerCase();
    }
  
    // Prepare Intl.RelativeTimeFormat
    const rtf = new Intl.RelativeTimeFormat(locale, {
      numeric: "auto",   // use "yesterday", "last week", etc. where possible
      style: "long"      // “5 minutes ago” (not “5 min. ago”)
    });
  
    // 2) Minutes
    const minutes = Math.floor(deltaSeconds / 60);
    if (minutes < 60) {
      return rtf.format(-minutes, "minute").toLowerCase();
    }
  
    // 3) Hours
    const hours = Math.floor(minutes / 60);
    if (hours < 24) {
      return rtf.format(-hours, "hour").toLowerCase();
    }
  
    // 4) Days
    const days = Math.floor(hours / 24);
    if (days < 7) {
      return rtf.format(-days, "day").toLowerCase();
    }
  
    // 5) Weeks
    const weeks = Math.floor(days / 7);
    if (weeks < 4) {
      return rtf.format(-weeks, "week").toLowerCase();
    }
  
    // 6) Months
    const months = Math.floor(days / 30);
    if (months < 12) {
      return rtf.format(-months, "month").toLowerCase();
    }
  
    // 7) Years
    const years = Math.floor(days / 365);
    
    return rtf.format(-years, "year").toLowerCase();
  }
  