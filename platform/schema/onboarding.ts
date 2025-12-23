import { z } from "zod";
import {
  AVAILABLE_DELIVERY_CHANNELS,
  AVAILABLE_KEY_SKILLS,
  PROFESSIONAL_STATUS,
} from "@/data/default";

// Create proper enum types
const ProfessionalStatusEnum = z.enum(
  PROFESSIONAL_STATUS.map((status) => status.label) as [string, ...string[]],
);
const KeySkillsEnum = z.enum(
  AVAILABLE_KEY_SKILLS.map((skill) => skill.label) as [string, ...string[]],
);
const DeliveryChannelsEnum = z.enum(
  AVAILABLE_DELIVERY_CHANNELS.map((channel) => channel.name) as [
    string,
    ...string[],
  ],
);

export const OnboardingSchema = z.object({
  role: ProfessionalStatusEnum,
  keySkills: z
    .array(KeySkillsEnum)
    .min(1, "Please select at least one skill")
    .max(3, "Select up to 3 skills"),
  deliveryChannels: z
    .array(DeliveryChannelsEnum)
    .min(1, "Please select at least one delivery channel"),
});

export type IOnboardingSchema = z.infer<typeof OnboardingSchema>;
