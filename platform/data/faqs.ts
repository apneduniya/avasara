export type faqsCategoriesType = "general" | "product-usage" | "pricing";

export const faqsData = [
  {
    category: "general",
    label: "General",
    activeColor: "#F4533D",
    questions: [
      {
        question: "What is Avasara?",
        answer:
          "Avasara finds gigs, hackathons, internships, tech events, grants and job openings across social feeds, bounty boards and career pages, then sends the best matches to you in real time.",
      },
      {
        question: "Who should use Avasara?",
        answer:
          "Students, freelancers, indie hackers and early-career pros who want fewer missed chances and faster results.",
      },
      {
        question: "How is Avasara different from job boards?",
        answer:
          "We scan social posts, bounties and company pages (not just listings) and only ping you when the match is strong.",
      },
      {
        question: "How and where will I get my matched opportunities?",
        answer:
          "You'll get alerts wherever works for you — on your dashboard, by email, or on Telegram. WhatsApp is coming soon! Just pick your favorite way and we'll handle the rest.",
      },
    ],
  },
  {
    category: "product-usage",
    label: "Product & Usage",
    activeColor: "#E09A00",
    questions: [
      {
        question: "How does Avasara find opportunities for me?",
        answer:
          "We scan 10+ public sources, score listings against your skills and preferences, and surface high-confidence matches first.",
      },
      {
        question: "How accurate are the matches?",
        answer:
          "We show you the most relevant matches first, and our recommendations get smarter as you interact with opportunities — so <b>the more you use Avasara, the better your results.</b>",
      },
      {
        question: "How fast will I get alerts?",
        answer:
          "As soon as a matching opportunity is found, you'll get an alert in real time—usually <b> within seconds to minutes</b> of it being posted.",
      },
      {
        question: "Does Avasara act as a middleman when I apply?",
        answer:
          "<b>No.</b> Avasara never stands between you and the opportunity. When you find something you like, we connect you directly to the original application or source. You always apply straight to the organization, not through us.",
      },
      {
        question: "Can I import my resume or social profiles?",
        answer:
          "<b>Yes!</b> Connect your social accounts (like LinkedIn, X, GitHub, etc.) and we'll use them to better understand your skills, interests, and recent updates. This helps us send you smarter, more relevant matches from day one.",
      },
    ],
  },
  {
    category: "pricing",
    label: "Pricing",
    activeColor: "#CC019E",
    questions: [
      {
        question: "What is the pricing?",
        answer:
          "Currently, we don't have a pricing plan. We're working on it and will let you know when it's ready.",
      },
      //   {
      //     question: "Can companies use Avasara to post roles or request matches?",
      //     answer:
      //       "Yes. We offer employer integrations and partner tooling for targeted matching. Book a demo for partnerships."
      //   }
    ],
  },
];
