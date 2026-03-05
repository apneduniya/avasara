import basicData from "@/data/basic.json";

export function OrganizationSchema() {
  const schema = {
    "@context": "https://schema.org",
    "@type": "Organization",
    "name": basicData.name,
    "url": basicData.website,
    "logo": `${basicData.website}${basicData.logo}`,
    "description": basicData.description,
    "sameAs": [
      basicData.socials.twitter
    ],
    "contactPoint": {
      "@type": "ContactPoint",
      "contactType": "customer support",
      "email": basicData.authors.email
    }
  };

  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: JSON.stringify(schema) }}
    />
  );
}
