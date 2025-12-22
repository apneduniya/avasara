import { cn } from "@/lib/utils";

// Badge color mapping for opportunity types - inspired by features.ts color palette
const OPPORTUNITY_TYPE_COLORS = {
    'job': 'border border-emerald-400 text-emerald-700 bg-emerald-50', // Green inspired by instant-alerts
    'internship': 'border border-amber-400 text-amber-700 bg-amber-50', // Yellow inspired by personalized-matching
    'freelance': 'border border-blue-400 text-blue-700 bg-blue-50', // Blue inspired by built-for-everyone
    'hackathon': 'border border-red-400 text-red-700 bg-red-50', // Red inspired by internet-opportunities
    'scholarship': 'border border-violet-400 text-violet-700 bg-violet-50', // Purple for education
    'fellowship': 'border border-cyan-400 text-cyan-700 bg-cyan-50', // Cyan for community
    'grant': 'border border-pink-400 text-pink-700 bg-pink-50', // Pink for funding
    'events': 'border border-orange-400 text-orange-700 bg-orange-50', // Orange for events 
    'other': 'border border-slate-400 text-slate-700 bg-slate-50' // Neutral gray
} as const;

/**
 * Get badge color classes for a given opportunity type
 * @param opportunityType - The opportunity type string
 * @returns Combined CSS classes for the badge
 */
export default function getBadgeColorClasses(opportunityType: string): string {
    const normalizedType = opportunityType.toLowerCase();
    const colorClass = OPPORTUNITY_TYPE_COLORS[normalizedType as keyof typeof OPPORTUNITY_TYPE_COLORS] || OPPORTUNITY_TYPE_COLORS.other;
    return cn(
        colorClass,
        'text-xs',
        'px-2',
        'py-1',
        'rounded-sm',
        'font-medium'
    );
}
