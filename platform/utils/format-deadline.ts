/**
 * Format deadline to compact human-readable format
 * @param deadline - The deadline date string
 * @returns Formatted deadline string
 */
export default function formatDeadline(deadline: string): string {
    const now = new Date();
    const deadlineDate = new Date(deadline);
    const diffTime = deadlineDate.getTime() - now.getTime();
    const diffSeconds = Math.floor(diffTime / 1000);
    
    // Past deadline
    if (diffSeconds < 0) {
        const pastSeconds = Math.abs(diffSeconds);
        const pastMinutes = Math.floor(pastSeconds / 60);
        const pastHours = Math.floor(pastMinutes / 60);
        const pastDays = Math.floor(pastHours / 24);
        const pastWeeks = Math.floor(pastDays / 7);
        const pastMonths = Math.floor(pastDays / 30);
        const pastYears = Math.floor(pastDays / 365);
        
        if (pastYears > 0) return `Expired ${pastYears}y ago`;
        if (pastMonths > 0) return `Expired ${pastMonths}mo ago`;
        if (pastWeeks > 0) return `Expired ${pastWeeks}w ago`;
        if (pastDays > 0) return `Expired ${pastDays}d ago`;
        if (pastHours > 0) return `Expired ${pastHours}h ago`;
        if (pastMinutes > 0) return `Expired ${pastMinutes}m ago`;
        return "Expired";
    }
    
    // Future deadline
    if (diffSeconds < 60) return "Due now";
    
    const minutes = Math.floor(diffSeconds / 60);
    if (minutes < 60) return `Due in ${minutes}m`;
    
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `Due in ${hours}h`;
    
    const days = Math.floor(hours / 24);
    if (days < 7) return `Due in ${days}d`;
    
    const weeks = Math.floor(days / 7);
    if (weeks < 4) return `Due in ${weeks}w`;
    
    const months = Math.floor(days / 30);
    if (months < 12) return `Due in ${months}mo`;
    
    const years = Math.floor(days / 365);
    return `Due in ${years}y`;
}