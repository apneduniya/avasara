import Footer from "@/components/layout/footer";
import Navbar from "@/components/layout/navbar";
import { constructMetaData, constructViewport } from "@/utils/create-metadata";

export const metadata = constructMetaData({
  title: "Privacy Policy | Avasara",
  description: "Privacy Policy for Avasara - Opportunity aggregation platform",
  url: "/privacy-policy",
});

export const viewport = constructViewport();

export default function PrivacyPolicy() {
  return (
    <>
      <Navbar />
      <main className="flex flex-col gap-32 w-full h-full py-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto prose prose-gray">
          <h1 className="text-4xl font-bold mb-4">PRIVACY POLICY</h1>
          <p className="text-gray-600 mb-8">Effective Date: 23 December 2025</p>

          <p>
            This Privacy Policy (&quot;Privacy Policy&quot;) explains how Avasara
            (&quot;Avasara&quot;, &quot;we&quot;, &quot;us&quot;,
            &quot;our&quot;), an independently operated project based in India,
            collects, uses, stores, shares, and protects information relating to
            users (&quot;User(s)&quot;, &quot;you&quot;, &quot;your&quot;) who
            access or use our website, applications, tools, social platforms, and
            related services (collectively, the &quot;Platform(s)&quot;).
          </p>

          <p>
            Avasara is an opportunity aggregation and discovery platform that
            aggregates opportunities from third-party platforms and uses
            user-provided and system-generated data to help connect users with
            relevant opportunities.
          </p>

          <p>
            This Privacy Policy applies to all information collected through the
            Platforms and Services and must be read together with our Terms and
            Conditions.
          </p>

          <p>
            By accessing or using the Services, you consent to the practices
            described in this Privacy Policy. If you do not agree, you must
            immediately discontinue use of the Services.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            1. COLLECTION OF INFORMATION
          </h2>

          <h3 className="text-xl font-semibold mt-6 mb-3">
            1.1 Information Collected Automatically
          </h3>
          <p>
            When you access or use the Services, we may automatically collect
            certain information, including but not limited to:
          </p>
          <ul className="list-disc pl-6 mb-4">
            <li>Internet Protocol (IP) address</li>
            <li>Device type, operating system, browser type and version</li>
            <li>Approximate location (country or city level)</li>
            <li>Usage data, interaction logs, and timestamps</li>
            <li>Referral URLs and session data</li>
            <li>Analytics data (page views, clicks, session duration, user flows)</li>
            <li>Cookies and tracking pixels from analytics providers</li>
          </ul>

          <h3 className="text-xl font-semibold mt-6 mb-3">
            1.2 Information You Provide
          </h3>
          <p>
            We may collect personal information that you voluntarily provide,
            including:
          </p>
          <ul className="list-disc pl-6 mb-4">
            <li>Name</li>
            <li>Email address</li>
            <li>
              Profile information (skills, interests, experience, preferences)
            </li>
            <li>
              Links to third-party profiles (e.g., GitHub, LinkedIn, portfolios)
            </li>
            <li>Communication data when you contact us</li>
          </ul>

          <h3 className="text-xl font-semibold mt-6 mb-3">
            1.3 Information from Third-Party Platforms
          </h3>
          <p>
            Avasara aggregates opportunities and related information from
            third-party platforms. We may also receive limited data:
          </p>
          <ul className="list-disc pl-6 mb-4">
            <li>From publicly available sources</li>
            <li>From platforms you explicitly connect or authorize</li>
            <li>From partners or service providers</li>
          </ul>
          <p>
            We do not control third-party platforms and are not responsible for
            their privacy practices.
          </p>

          <h3 className="text-xl font-semibold mt-6 mb-3">
            1.4 AI-Generated and Inferred Data
          </h3>
          <p>
            We may generate inferred data using automated or AI-based systems,
            such as:
          </p>
          <ul className="list-disc pl-6 mb-4">
            <li>Opportunity recommendations</li>
            <li>Matching scores</li>
            <li>Categorization or tagging of opportunities</li>
          </ul>
          <p>
            Such data is used solely to improve relevance and user experience.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            2. USE OF INFORMATION
          </h2>
          <p>We use collected information for the following purposes:</p>
          <ol className="list-decimal pl-6 mb-4">
            <li>Operating and maintaining the Platform</li>
            <li>Aggregating, categorizing, and displaying opportunities</li>
            <li>Matching users with relevant opportunities</li>
            <li>Personalizing content and recommendations</li>
            <li>Communicating updates, notices, and support messages</li>
            <li>Improving platform functionality and performance</li>
            <li>Preventing fraud, abuse, or misuse</li>
            <li>Complying with legal and regulatory obligations</li>
            <li>Protecting our rights, users, and systems</li>
          </ol>
          <p>We do not sell personal data.</p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            3. SHARING OF INFORMATION
          </h2>
          <p>We may share information in limited circumstances, including:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>
              With service providers assisting in hosting, analytics,
              communications, or security
            </li>
            <li>
              With analytics providers (Google Analytics, PostHog, Vercel Analytics)
              to analyze platform usage and improve our services
            </li>
            <li>
              With third-party platforms when you explicitly choose to engage with
              an opportunity
            </li>
            <li>With legal or regulatory authorities when required by law</li>
            <li>
              In connection with a business transfer, restructuring, or
              acquisition
            </li>
          </ul>
          <p>
            All service providers are required to process information only on our
            instructions.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            4. THIRD-PARTY OPPORTUNITIES &amp; PLATFORMS
          </h2>
          <p>Avasara acts as an aggregator and discovery layer.</p>
          <p>We do not:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>Create or own third-party opportunities</li>
            <li>
              Guarantee accuracy, availability, or legitimacy of opportunities
            </li>
            <li>Control third-party hiring, selection, or payments</li>
          </ul>
          <p>
            Users are responsible for conducting their own due diligence before
            engaging with any opportunity.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            5. AI AND AUTOMATED SYSTEMS
          </h2>
          <p>We may use automated systems and artificial intelligence to:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>Recommend opportunities</li>
            <li>Rank or filter listings</li>
            <li>Improve matching accuracy</li>
          </ul>
          <p>
            AI-generated outputs may be inaccurate or incomplete. Users should
            independently verify any information before relying on it.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            6. COOKIES AND TRACKING TECHNOLOGIES
          </h2>
          <p>We may use cookies and similar technologies to:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>Remember user preferences</li>
            <li>Analyze platform usage</li>
            <li>Improve performance</li>
          </ul>
          <p>
            You may disable cookies via browser settings, though some features may
            not function correctly.
          </p>

          <h3 className="text-xl font-semibold mt-6 mb-3">
            6.1 Analytics and Tracking Services
          </h3>
          <p>
            We use third-party analytics services to understand how users interact
            with our Platform:
          </p>
          <ul className="list-disc pl-6 mb-4">
            <li>
              <strong>Google Analytics</strong> (Google LLC): Collects information
              about your use of the Platform, including page views, session duration,
              device information, and approximate location. Google Analytics uses
              cookies and similar technologies.{" "}
              <a
                href="https://policies.google.com/privacy"
                className="text-blue-600 hover:underline"
                target="_blank"
                rel="noopener noreferrer"
              >
                Google Privacy Policy
              </a>
              . You can opt-out via{" "}
              <a
                href="https://tools.google.com/dlpage/gaoptout"
                className="text-blue-600 hover:underline"
                target="_blank"
                rel="noopener noreferrer"
              >
                Google Analytics Opt-out Browser Add-on
              </a>
              .
            </li>
            <li>
              <strong>PostHog</strong> (PostHog Inc.): Collects user interactions,
              events, and session data to help us improve platform functionality and
              user experience.{" "}
              <a
                href="https://posthog.com/privacy"
                className="text-blue-600 hover:underline"
                target="_blank"
                rel="noopener noreferrer"
              >
                PostHog Privacy Policy
              </a>
              .
            </li>
            <li>
              <strong>Vercel Analytics</strong> (Vercel Inc.): Collects aggregated
              performance metrics and usage statistics.{" "}
              <a
                href="https://vercel.com/legal/privacy-policy"
                className="text-blue-600 hover:underline"
                target="_blank"
                rel="noopener noreferrer"
              >
                Vercel Privacy Policy
              </a>
              .
            </li>
          </ul>
          <p>
            These services may process your data in countries outside your
            jurisdiction. By using our Platform, you consent to this data processing.
            You can manage your cookie preferences through our cookie consent banner
            or your browser settings.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            7. DATA PROTECTION &amp; USER RIGHTS
          </h2>
          <p>We comply with applicable data protection laws, including:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>India&apos;s Digital Personal Data Protection Act, 2023</li>
            <li>GDPR, where applicable</li>
          </ul>
          <p>You may request:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>Access to your personal data</li>
            <li>Correction or deletion</li>
            <li>Restriction of processing</li>
            <li>Withdrawal of consent</li>
          </ul>
          <p>Requests can be made via the contact details below.</p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            8. DATA SECURITY &amp; RETENTION
          </h2>
          <p>We implement reasonable administrative and technical safeguards.</p>
          <p>However, no system can guarantee absolute security.</p>
          <p>
            Personal data is retained only as long as necessary for the purposes
            outlined or as required by law.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            9. CHILDREN&apos;S PRIVACY
          </h2>
          <p>
            The Services are not intended for individuals under the age of 13.
          </p>
          <p>
            If we become aware of such data, we will take reasonable steps to
            delete it.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            10. CHANGES TO THIS PRIVACY POLICY
          </h2>
          <p>
            We reserve the right to update this Privacy Policy at any time.
            Continued use of the Services constitutes acceptance of the revised
            policy.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            11. CONTACT INFORMATION
          </h2>
          <p>Project Name: Avasara</p>
          <p>
            Website:{" "}
            <a
              href="https://useavasara.com/"
              className="text-blue-600 hover:underline"
            >
              https://useavasara.com/
            </a>
          </p>
          <p>
            Email:{" "}
            <a
              href="mailto:adarsh@useavasara.com"
              className="text-blue-600 hover:underline"
            >
              adarsh@useavasara.com
            </a>
          </p>
          <p>Location: India</p>
        </div>
      </main>
      <Footer />
    </>
  );
}
