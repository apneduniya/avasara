import platformLogoData from "@/data/platform-logo.json";

export const PROFESSIONAL_STATUS = [
  {
    icon: "/assets/icons/open-book.svg",
    color: "#3474FF",
    bgColor: "#C6D8FF",
    title: "Student",
    label: "student",
  },
  {
    icon: "/assets/icons/id-card.svg",
    color: "#741307",
    bgColor: "#FEEEEC",
    title: "Employed",
    label: "employed",
  },
  {
    icon: "/assets/icons/briefcase.svg",
    color: "#7A5400",
    bgColor: "#FFF2D7",
    title: "Freelancer",
    label: "freelancer",
  },
  {
    icon: "/assets/icons/tree.svg",
    color: "#F4533E",
    bgColor: "#FDDDD9",
    title: "Intern",
    label: "intern",
  },
  {
    icon: "/assets/icons/coffee-cup.svg",
    color: "#328054",
    bgColor: "#D7F4E4",
    title: "Indie Hacker",
    label: "indie_hacker",
  },
  {
    color: "#8E8E93",
    bgColor: "#E5E5E5",
    title: "Other",
    label: "other",
  },
];

export const AVAILABLE_KEY_SKILLS = [
  { title: "Full Stack Development", label: "full_stack_development" },
  { title: "Blockchain", label: "blockchain" },
  { title: "UI/UX Design", label: "ui_ux_design" },
  { title: "Cybersecurity", label: "cybersecurity" },
  { title: "Game Development", label: "game_development" },
  { title: "Artificial Intelligence", label: "artificial_intelligence" },
  { title: "Technical Writing", label: "technical_writing" },
  { title: "Content Creation", label: "content_creation" },
  { title: "Digital Marketing", label: "digital_marketing" },
  { title: "Graphic Design", label: "graphic_design" },
  { title: "Video Editing", label: "video_editing" },
  { title: "Community Manager", label: "community_manager" },
];

export const AVAILABLE_DELIVERY_CHANNELS = [
  {
    name: platformLogoData.whatsapp.name.charAt(0).toUpperCase() +
      platformLogoData.whatsapp.name.slice(1).toLowerCase(),
    description: platformLogoData.whatsapp.description,
    icon: platformLogoData.whatsapp.logo,
    recommended: true,
  },
  {
    name:
      platformLogoData.telegram.name.charAt(0).toUpperCase() +
      platformLogoData.telegram.name.slice(1).toLowerCase(),
    description: platformLogoData.telegram.description,
    icon: platformLogoData.telegram.logo,
    recommended: false,
  },
];


export const MIN_THRESHOLD_FOR_ABBREVIATION = 1000000; // 1 million

export const TELEGRAM_BOT_USERNAME = process.env.NEXT_PUBLIC_TELEGRAM_BOT_USERNAME;
