/**
 * Truncate a string to a maximum length
 * @param str - The string to truncate
 * @param maxLength - The maximum length of the string
 * @returns The truncated string
 */
export default function truncateString(
  str: string | null | undefined,
  maxLength: number = 100,
): string {
  if (!str) return "";
  if (str.length <= maxLength) return str;
  let truncated = str.slice(0, maxLength);
  if (truncated.endsWith(" ")) {
    truncated = truncated.slice(0, -1);
  }
  return truncated + "...";
}
