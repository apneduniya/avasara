import LogoWithText from "@/components/common/logo/logo-with-text";
import basicInfo from "@/data/basic.json";
import links from "@/data/links.json";
import Link from "next/link";

export default function Footer() {
    const currentYear = new Date().getFullYear();

    return (
        <footer className="w-full bg-gray-50 border-t border-gray-200 xl:mt-2 mt-16">
            <div className="max-w-7xl mx-auto px-12 py-12">
                <div className="grid grid-cols-1 lg:grid-cols-6 gap-8">
                    {/* Logo and Description */}
                    <div className="col-span-1 lg:col-span-3">
                        <LogoWithText className="h-24 w-auto mb-4" />
                        <p className="text-gray-600 text-sm leading-relaxed max-w-md">
                            {basicInfo.footerDescription}
                        </p>
                    </div>

                    {/* Quick Links */}
                    <div>
                        <h3 className="font-semibold text-gray-900 mb-4">Quick Links</h3>
                        <ul className="space-y-2">
                            {links.quickLinks.map((link, index) => (
                                <li key={index}>
                                    <Link
                                        href={link.href}
                                        className="text-gray-600 hover:text-blue-primary text-sm transition-colors"
                                    >
                                        {link.label}
                                    </Link>
                                </li>
                            ))}
                        </ul>
                    </div>

                    {/* Contact & Social */}
                    <div>
                        <h3 className="font-semibold text-gray-900 mb-4">Connect</h3>
                        <ul className="space-y-2">
                            {links.connectLinks.map((link, index) => (
                                <li key={index}>
                                    <Link
                                        href={link.href}
                                        target={link.target}
                                        rel={link.rel}
                                        className="text-gray-600 hover:text-blue-primary text-sm transition-colors"
                                    >
                                        {link.label}
                                    </Link>
                                </li>
                            ))}
                        </ul>
                    </div>

                    {/* About */}
                    <div>
                        <h3 className="font-semibold text-gray-900 mb-4">About</h3>
                        <ul className="space-y-2">
                            {links.aboutLinks.map((link, index) => (
                                <li key={index}>
                                    <Link
                                        href={link.href}
                                        target="_blank"
                                        rel="noopener noreferrer nofollow"
                                        className="text-gray-600 hover:text-blue-primary text-sm transition-colors"
                                    >
                                        {link.label}
                                    </Link>
                                </li>
                            ))}
                        </ul>
                    </div>
                </div>

                {/* Bottom Bar */}
                <div className="border-t border-gray-200 mt-8 pt-8 flex flex-col lg:flex-row justify-between items-center">
                    <p className="text-gray-500 text-sm">
                        © {currentYear} {basicInfo.name}. All rights reserved.
                    </p>
                </div>
            </div>
        </footer>
    );
}