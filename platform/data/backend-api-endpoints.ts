export enum BackendApiEndpoint {
  USERS_ONBOARDING = "/users/onboarding",
  USERS_PROFILE = "/users/profile",
  USERS_ONBOARDING_STATUS = "/users/onboarding-status",
  USERS_CURRENT_LOCATION = "/users/current-location",

  OPPORTUNITIES = "/opportunities/",
  OPPORTUNITIES_SEARCH = "/opportunities/search",
  OPPORTUNITIES_FOR_YOU = "/opportunities/for-you",
  OPPORTUNITIES_BOOKMARKED = "/opportunities/bookmarked",

  STATS_PUBLIC_OPPORTUNITIES = "/stats/public/opportunities",

  INVITE_CODES_VALIDATE = "/invite-codes/validate",
  INVITE_CODES_REDEEM = "/invite-codes/redeem",

  NOTIFICATIONS_PREFERENCES = "/notifications/preferences",
  NOTIFICATIONS_CHANNELS_STATUS = "/notifications/channels/status",
  NOTIFICATIONS_TELEGRAM_BOT_LINK = "/notifications/telegram/bot-link",
  NOTIFICATIONS_POKE_CONNECT = "/notifications/poke/connect",
  NOTIFICATIONS_POKE_DISCONNECT = "/notifications/poke/disconnect",
}
