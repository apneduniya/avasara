import { AVAILABLE_DELIVERY_CHANNELS, AVAILABLE_KEY_SKILLS, PROFESSIONAL_STATUS } from "@/data/default";

export type ProfessionalStatus = typeof PROFESSIONAL_STATUS[number];
export type KeySkill = typeof AVAILABLE_KEY_SKILLS[number];
export type DeliveryChannel = typeof AVAILABLE_DELIVERY_CHANNELS[number]['name'];