import platformLogoData from "@/data/platform-logo.json";


export const PROFESSIONAL_STATUS = [
  "student",
  "employed",
  "freelancer",
  "intern",
  "indie_hacker",
  "other"
];


export const AVAILABLE_KEY_SKILLS = [
  'full_stack_development',
  'blockchain',
  'ui_ux_design',
  'cybersecurity',
  'game_development',
  'artificial_intelligence',
  'technical_writing',
  'content_creation',
  'digital_marketing',
  'graphic_design',
  'video_editing',
  'community_manager'
];


export const AVAILABLE_DELIVERY_CHANNELS = [
    {
        name: platformLogoData.telegram.name.charAt(0).toUpperCase() + platformLogoData.telegram.name.slice(1).toLowerCase(),
        description: platformLogoData.telegram.description,
        icon: platformLogoData.telegram.logo,
        recommended: true,
    },
    {
        name: platformLogoData.email.name.charAt(0).toUpperCase() + platformLogoData.email.name.slice(1).toLowerCase(),
        description: platformLogoData.email.description,
        icon: platformLogoData.email.logo,
        recommended: false,
    }
]

