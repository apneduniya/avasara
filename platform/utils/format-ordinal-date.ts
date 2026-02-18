/**
 * Format a date to ordinal format (e.g., "1st Jan, 2024")
 * @param date - The date to format
 * @returns Formatted date string with ordinal day
 */
export default function formatOrdinalDate(date: Date | string): string {
  const dateObj = typeof date === 'string' ? new Date(date) : date;

  return dateObj.toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).replace(/^(\d{1,2}) ([A-Za-z]{3}) (\d{4})$/, (match, day, month, year) => {
    const dayNum = parseInt(day, 10);
    const getOrdinal = (n: number) => {
      const s = ["th", "st", "nd", "rd"];
      const v = n % 100;
      return n + (s[(v - 20) % 10] || s[v] || s[0]);
    };
    return `${getOrdinal(dayNum)} ${month}, ${year}`;
  });
}