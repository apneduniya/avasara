import { AlertConfig } from "@/types/alerts";

/**
 * Global alert configurations
 * 
 * Alerts are ordered by priority (higher = shown first).
 * Only the highest priority alert is shown at a time (PM trick: never show more than one).
 * Priority should reflect impact on recommendation quality.
 */
export const ALERT_CONFIGS: AlertConfig[] = [
  {
    id: "telegram-bot-not-started",
    priority: 110, // Highest priority - user connected username but hasn't started bot
    condition: (user) => {
      return (
        user?.opportunity_delivery_channel?.is_telegram === true &&
        !!user?.opportunity_delivery_channel?.telegram_username &&
        !user?.opportunity_delivery_channel?.telegram_chat_id
      );
    },
    message: "Start the Telegram bot to receive notifications",
    variant: "warning",
    dismissible: false,
    onInteract: "open-modal",
    modalComponent: "NotificationsDialog",
  },
  {
    id: "telegram-not-connected",
    priority: 100, // High priority - impacts delivery channel functionality
    condition: (user) => {
      return (
        user?.opportunity_delivery_channel?.is_telegram === true &&
        !user?.opportunity_delivery_channel?.telegram_username
      );
    },
    message: "You selected Telegram but didn't connect it",
    variant: "warning",
    dismissible: false,
    onInteract: "open-modal",
    modalComponent: "NotificationsDialog",
  },
  {
    id: "no-preferred-channel",
    priority: 95, // Below connection alerts, above profile completion
    condition: (user) => {
      return (
        user?.onboarding_status === true &&
        !user?.opportunity_delivery_channel?.preferred_channel
      );
    },
    message: "Please select a preferred notification channel",
    variant: "warning",
    dismissible: false,
    onInteract: "open-modal",
    modalComponent: "NotificationsDialog",
  },
  // Future alerts can be added here with appropriate priority:
  // - Profile completion alerts (priority 90)
  // - Skills alerts (priority 80)
  // - Other recommendation quality improvements (lower priorities)
];

