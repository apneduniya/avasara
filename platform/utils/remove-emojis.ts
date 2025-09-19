/**
 * Remove emojis from a string
 * @param str - The string to remove emojis from
 * @returns The string with emojis removed
 */
export default function removeEmojis(str: string): string {
    // Regular expression to match emojis
    // This covers most emoji ranges including:
    // - Basic emojis (U+1F600-U+1F64F)
    // - Emoticons (U+1F300-U+1F5FF)
    // - Transport and map symbols (U+1F680-U+1F6FF)
    // - Miscellaneous symbols (U+2600-U+26FF)
    // - Dingbats (U+2700-U+27BF)
    // - Supplemental symbols and pictographs (U+1F900-U+1F9FF)
    // - Symbols and pictographs extended-A (U+1FA70-U+1FAFF)
    // - And other emoji ranges
    const emojiRegex = /[\u{1F600}-\u{1F64F}]|[\u{1F300}-\u{1F5FF}]|[\u{1F680}-\u{1F6FF}]|[\u{1F1E0}-\u{1F1FF}]|[\u{2600}-\u{26FF}]|[\u{2700}-\u{27BF}]|[\u{1F900}-\u{1F9FF}]|[\u{1FA70}-\u{1FAFF}]|[\u{1F018}-\u{1F0FF}]|[\u{1F200}-\u{1F2FF}]/gu;
    
    return str.replace(emojiRegex, '').trim();
}

/**
 * Remove emojis and clean up extra whitespace
 * @param str - The string to remove emojis from
 * @returns The string with emojis removed and whitespace cleaned
 */
export function removeEmojisAndClean(str: string): string {
    return removeEmojis(str).replace(/\s+/g, ' ').trim();
}
