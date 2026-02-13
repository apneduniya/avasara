import { constructMetaData, constructViewport } from "@/utils/create-metadata";
import Footer from "@/components/layout/footer";
import Navbar from "@/components/layout/navbar";


export const metadata = constructMetaData({
  title: "Terms and Conditions | Avasara",
  description:
    "Terms and Conditions for Avasara - Opportunity aggregation platform",
  url: "/terms-and-conditions",
});

export const viewport = constructViewport();


export default function TermsAndConditions() {
  return (
    <>
      <Navbar />
      <main className="flex flex-col gap-32 w-full h-full py-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto prose prose-gray">
          <h1 className="text-4xl font-bold mb-4">TERMS AND CONDITIONS</h1>
          <p className="text-gray-600 mb-8">Effective Date: 23 December 2025</p>

          <p>
            These Terms and Conditions (&quot;Terms&quot;) govern access to and
            use of the website, applications, tools, and services
            (&quot;Services&quot;) provided by Avasara (&quot;we&quot;,
            &quot;us&quot;, &quot;our&quot;), an independently operated project
            based in India.
          </p>

          <p>
            By accessing or using the Services, you agree to be bound by these
            Terms and our Privacy Policy.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            1. NATURE OF THE PLATFORM
          </h2>
          <p>
            Avasara is an opportunity aggregation platform that collects, curates,
            and presents opportunities sourced from third-party platforms.
          </p>
          <p>Avasara does not:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>Act as an employer, recruiter, agent, or broker</li>
            <li>Guarantee outcomes, selection, or compensation</li>
            <li>
              Participate in agreements between users and opportunity providers
            </li>
          </ul>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            2. USER ELIGIBILITY
          </h2>
          <p>You must:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>Be legally capable of entering into a binding agreement</li>
            <li>Use the Services in compliance with applicable laws</li>
          </ul>
          <p>
            If you are accessing on behalf of an organization, you represent that
            you have authority to bind such organization.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">3. USER ACCOUNTS</h2>
          <p>You are responsible for:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>Maintaining accurate account information</li>
            <li>Safeguarding login credentials</li>
            <li>All activity conducted through your account</li>
          </ul>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            4. USER RESPONSIBILITIES
          </h2>
          <p>You agree not to:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>Misrepresent identity or qualifications</li>
            <li>Use the Services for unlawful or harmful purposes</li>
            <li>Scrape, duplicate, or resell platform data without permission</li>
            <li>Interfere with platform security or functionality</li>
          </ul>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            5. THIRD-PARTY OPPORTUNITIES
          </h2>
          <p>
            Opportunities displayed on Avasara originate from third-party
            platforms.
          </p>
          <p>Avasara is not responsible for:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>Opportunity accuracy</li>
            <li>Application outcomes</li>
            <li>Payments, contracts, or disputes</li>
          </ul>
          <p>All engagements occur directly between users and third parties.</p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            6. FEES AND AVAILABILITY
          </h2>
          <p>Certain features may be offered free or paid.</p>
          <p>Unless stated otherwise:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>Fees are non-refundable</li>
            <li>Platform availability is not guaranteed</li>
          </ul>
          <p>
            We use analytics and tracking technologies to improve platform
            performance, understand user behavior, and enhance your experience. This
            data collection is detailed in our Privacy Policy.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            7. INTELLECTUAL PROPERTY
          </h2>
          <p>
            All platform content, software, branding, and designs belong to
            Avasara or its licensors.
          </p>
          <p>User-submitted feedback may be used without compensation.</p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">8. TERMINATION</h2>
          <p>We may suspend or terminate access:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>For violation of these Terms</li>
            <li>To protect platform integrity</li>
            <li>For operational or legal reasons</li>
          </ul>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            9. DISCLAIMER OF WARRANTIES
          </h2>
          <p>
            The Services are provided on an &quot;as-is&quot; and
            &quot;as-available&quot; basis.
          </p>
          <p>
            We make no warranties regarding accuracy, reliability, or
            availability.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            10. LIMITATION OF LIABILITY
          </h2>
          <p>
            To the maximum extent permitted by law, Avasara shall not be liable
            for:
          </p>
          <ul className="list-disc pl-6 mb-4">
            <li>Indirect or consequential damages</li>
            <li>Loss of opportunities, data, or reputation</li>
            <li>Actions or omissions of third parties</li>
          </ul>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            11. INDEMNIFICATION
          </h2>
          <p>You agree to indemnify Avasara from claims arising out of:</p>
          <ul className="list-disc pl-6 mb-4">
            <li>Your use of the Services</li>
            <li>Violation of these Terms</li>
            <li>Misrepresentation or unlawful conduct</li>
          </ul>

          <h2 className="text-2xl font-semibold mt-8 mb-4">12. GOVERNING LAW</h2>
          <p>
            These Terms shall be governed by and construed in accordance with the
            laws of India.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">13. MODIFICATIONS</h2>
          <p>
            We may update these Terms at any time. Continued use constitutes
            acceptance of the revised Terms.
          </p>

          <h2 className="text-2xl font-semibold mt-8 mb-4">
            14. CONTACT INFORMATION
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
