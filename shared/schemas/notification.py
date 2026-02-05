from enum import Enum
from typing import Literal, Optional, Dict
from pydantic import BaseModel
from shared.schemas.users_profile import OpportunityDeliveryChannel

class ChannelStatus(str, Enum):
    """Status of a delivery channel."""
    ACTIVE = "active"
    CONNECTED = "connected"
    NOT_CONNECTED = "not_connected"

class DeliveryChannelStatusResponse(BaseModel):
    """Response schema for individual channel statuses."""
    telegram: ChannelStatus
    whatsapp: ChannelStatus

class NotificationPreferencesResponse(BaseModel):
    """Response schema for notification preferences."""
    notifications_paused: bool
    notification_frequency: Literal["realtime", "daily", "weekly"]
    opportunity_delivery_channel: Optional[OpportunityDeliveryChannel] = None

class UpdateNotificationPreferencesRequest(BaseModel):
    """Request schema for updating notification preferences."""
    notifications_paused: Optional[bool] = None
    notification_frequency: Optional[Literal["realtime", "daily", "weekly"]] = None
    opportunity_delivery_channel: Optional[OpportunityDeliveryChannel] = None
