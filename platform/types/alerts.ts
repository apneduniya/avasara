import { UserProfile } from "./users";

/**
 * Alert interaction types
 */
export type AlertInteraction = "open-modal" | "navigate" | "none";

/**
 * Alert visual variants
 */
export type AlertVariant = "warning" | "success" | "default" | "destructive";

/**
 * Configuration for a global alert
 */
export interface AlertConfig {
  /** Unique identifier for the alert */
  id: string;
  
  /** Priority level - higher priority alerts are shown first (ordered by impact on recommendation quality) */
  priority: number;
  
  /** Function that determines if this alert should be shown based on user profile state */
  condition: (user: UserProfile | null) => boolean;
  
  /** Alert message to display */
  message: string;
  
  /** Visual variant/style of the alert */
  variant: AlertVariant;
  
  /** Whether the alert can be dismissed by the user */
  dismissible: boolean;
  
  /** What happens when the user interacts with the alert */
  onInteract: AlertInteraction;
  
  /** Component name to render in modal (required if onInteract is "open-modal") */
  modalComponent?: string;
  
  /** URL to navigate to (required if onInteract is "navigate") */
  navigateTo?: string;
}

