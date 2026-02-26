/**
 * Formats a location string by showing only the part before the first comma,
 * or truncating it if no comma is present and it exceeds a certain length.
 * 
 * @param location - The location string to format
 * @param maxLength - Maximum length if no comma is present (default: 20)
 * @returns The formatted location string
 */
export default function formatLocation(
    location: string | null | undefined,
    maxLength: number = 25
): string {
    if (!location) return "";

    // If there's a comma, show words before the first comma
    if (location.includes(",")) {
        return location.split(",")[0].trim();
    }

    // If no comma but it crosses specific chars length, truncate it
    if (location.length > maxLength) {
        return location.substring(0, maxLength).trim() + "...";
    }

    return location;
}
