"use client";

import LogoWithText from "@/components/common/logo/logo-with-text";
import links from "@/data/links.json";
import Link from "next/link";
import PrimaryButton from "@/components/common/buttons/primary";
import useMediaQuery from "@/hooks/use-media-query";
import { useState, useEffect } from "react";
import styles from "@/styles/navbar.module.css";
import { cn } from "@/lib/utils";
import { useAuth } from "@/hooks/use-auth";
import { Skeleton } from "@/components/ui/skeleton";
import { authClient } from "@/lib/auth-client";

interface NavbarProps {
  bottomBorder?: boolean;
}

export default function Navbar({ bottomBorder = false }: NavbarProps) {
  const isMobile = useMediaQuery("(max-width: 768px)");
  const [isActive, setIsActive] = useState(false);
  const [hasScrolled, setHasScrolled] = useState(false);
  const { isAuthenticated, isLoading: isAuthLoading } = useAuth();

  useEffect(() => {
    const handleScroll = () => {
      setHasScrolled(window.scrollY > 0);
    };

    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  const handleClick = () => {
    setIsActive(!isActive);
  };

  const loginButton = () => {
    const handleLogin = () => {
      authClient.signIn.social({
        provider: "google",
        callbackURL: "/dashboard",
      });
    };

    if (isAuthLoading) return <div className="w-52 h-16 rounded-lg bg-slate-200 animate-pulse"></div>;

    if (isAuthenticated) {
      return (
        <Link href="/dashboard">
          <PrimaryButton className="px-16">
            <span className="text-sm font-medium">Dashboard</span>
          </PrimaryButton>
        </Link>
      );
    }
    return (
      <PrimaryButton className="px-16" onClick={handleLogin}>
        <span className="text-sm font-medium">Login</span>
      </PrimaryButton>
    );
  };

  const menu = (
    <button onClick={handleClick}>
      <svg
        className={cn(
          styles.mobileHam,
          styles.mobileHam1,
          isActive && styles.mobileHamActive,
        )}
        viewBox="0 0 100 100"
        width="70"
      >
        <path
          className={cn(styles.mobileHamLine, styles.mobileHamTop)}
          d="m 30,33 h 40 c 0,0 9.044436,-0.654587 9.044436,-8.508902 0,-7.854315 -8.024349,-11.958003 -14.89975,-10.85914 -6.875401,1.098863 -13.637059,4.171617 -13.637059,16.368042 v 40"
        />
        <path
          className={cn(styles.mobileHamLine, styles.mobileHamMiddle)}
          d="m 30,47 h 40"
        />
        <path
          className={cn(styles.mobileHamLine, styles.mobileHamBottom)}
          d="m 30,61 h 40 c 12.796276,0 15.357889,-11.717785 15.357889,-26.851538 0,-15.133752 -4.786586,-27.274118 -16.667516,-27.274118 -11.88093,0 -18.499247,6.994427 -18.435284,17.125656 l 0.252538,40"
        />
      </svg>
    </button>
  );

  const menuItems = (
    <div className="flex flex-col items-center justify-center gap-12 h-dvh w-dvw bg-white fixed top-0 right-0 z-50">
      <div className="flex flex-col gap-8 items-center justify-center">
        {links.quickLinks.map((link, index) => (
          <Link key={index} href={link.href} onClick={handleClick}>
            <span className="text-sm font-medium hover:text-blue-primary transition-colors text-center text-slate-600">
              {link.label}
            </span>
          </Link>
        ))}
      </div>
      <div>{loginButton()}</div>
    </div>
  );

  if (isMobile) {
    return (
      <>
        <nav className={cn("sticky top-0 left-0 right-0 bg-white w-full flex justify-between items-center z-50 px-4 md:px-8 lg:px-16 py-4", (hasScrolled || bottomBorder) && "border-b border-slate-200")}>
          <Link href="/">
            <LogoWithText className="w-52" />
          </Link>
          {menu}
          {isActive && menuItems}
        </nav>
      </>
    );
  }

  return (
    <>
      <nav className={cn(
        "sticky top-0 left-0 right-0 bg-white w-full flex justify-between items-center z-50 px-4 md:px-8 lg:px-16 py-4 transition-all duration-300",
        (hasScrolled || bottomBorder) && "border-b border-slate-200"
      )}>
        <Link href="/">
          <LogoWithText className="w-52" />
        </Link>
        <div className="flex items-center gap-12">
          {links.quickLinks.map((link, index) => (
            <Link key={index} href={link.href}>
              <span className="text-sm font-medium hover:text-blue-primary transition-colors">
                {link.label}
              </span>
            </Link>
          ))}
        </div>
        {loginButton()}
      </nav>
    </>
  );
}
