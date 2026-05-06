export type NotificationFrequency = "realtime" | "daily" | "weekly";

export interface IOpportunityDeliveryChannel {
  preferred_channel?: "telegram" | "whatsapp" | "poke" | null;
  is_telegram?: boolean;
  telegram_username?: string | null;
  telegram_chat_id?: number | null;
  is_whatsapp?: boolean;
  whatsapp_phone_number?: string | null;
  whatsapp_verified?: boolean;
  is_poke?: boolean;
  poke_key_hint?: string | null;
  is_email?: boolean;
  has_delivery_channel_connected_before?: boolean;
}

export interface INotificationPreferences {
  notifications_paused: boolean;
  notification_frequency: NotificationFrequency;
  opportunity_delivery_channel: IOpportunityDeliveryChannel | null;
}

export interface IUpdateNotificationPreferencesRequest {
  notifications_paused?: boolean;
  notification_frequency?: NotificationFrequency;
  opportunity_delivery_channel?: IOpportunityDeliveryChannel;
}

export type ChannelStatus = "active" | "connected" | "not_connected" | "error";

export interface IDeliveryChannelStatus {
  telegram: ChannelStatus;
  whatsapp: ChannelStatus;
  poke: ChannelStatus;
}

export interface IPokeConnectionResponse {
  status: ChannelStatus;
  key_hint?: string | null;
}
