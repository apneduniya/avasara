import { faqsData } from "@/data/faqs";

/** Strip HTML tags for schema.org (FAQPage requires plain text) */
function stripHtml(html: string): string {
  return html.replace(/<[^>]*>/g, "").trim();
}

export function FAQSchema() {
  const mainEntity = faqsData.flatMap((cat) =>
    cat.questions.map((q) => ({
      "@type": "Question",
      name: q.question,
      acceptedAnswer: {
        "@type": "Answer",
        text: stripHtml(q.answer),
      },
    }))
  );

  const schema = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity,
  };

  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: JSON.stringify(schema) }}
    />
  );
}
