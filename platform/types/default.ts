import {
  AVAILABLE_DELIVERY_CHANNELS,
  AVAILABLE_KEY_SKILLS,
  PROFESSIONAL_STATUS,
} from "@/data/default";

export type ProfessionalStatus = (typeof PROFESSIONAL_STATUS)[number]["label"];
export type KeySkill = (typeof AVAILABLE_KEY_SKILLS)[number]["label"];
export type DeliveryChannel =
  "telegram" | "whatsapp";
