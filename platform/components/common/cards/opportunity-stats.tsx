"use client";

import { useMemo } from "react";
import { BriefcaseBusinessIcon } from "lucide-react";
import { useOpportunityStats } from "@/hooks/use-opportunity-stats";
import { useAuth } from "@/hooks/use-auth";
import { useCountryFromIP } from "@/hooks/use-country-from-ip";
import { Skeleton } from "@/components/ui/skeleton";
import formatNumber from "@/utils/format-number";
import { getCurrencyFromCountry } from "@/utils/country-to-currency";


export default function OpportunityStatsCard() {
  const { user, isLoading: isAuthLoading } = useAuth();

  // Always call hooks in the same order, regardless of loading state
  // 1. Determine if we need IP detection
  const hasUserCurrency = !!(user?.preferred_currency || user?.country);

  // 2. IP detection (only if user currency is missing and auth is loaded)
  const { country: detectedCountry, isLoading: isIPLoading } = useCountryFromIP({
    enabled: !isAuthLoading && !hasUserCurrency
  });

  // 3. Resolve currency once we have enough info
  const currency = useMemo(() => {
    if (user?.preferred_currency) return user.preferred_currency;
    if (user?.country) return getCurrencyFromCountry(user.country);
    if (detectedCountry) return getCurrencyFromCountry(detectedCountry);
    // If we're still loading IP, we return null to signal we're not ready
    if (!hasUserCurrency && isIPLoading) return null;
    return "usd";
  }, [user?.preferred_currency, user?.country, detectedCountry, hasUserCurrency, isIPLoading]);

  // 4. Fetch stats (only once currency is resolved and auth is loaded)
  const { stats } = useOpportunityStats(currency || "usd", {
    enabled: !isAuthLoading && !!currency
  });

  // Show loading state if auth is still loading or stats haven't loaded yet
  if (isAuthLoading || !stats) {
    return <div className="w-full h-24 rounded-4xl bg-slate-200 animate-pulse"></div>;
  }

  const { symbol, amount } = stats.total_opportunity_value;
  const { opportunity_listed } = stats;

  const formattedAmount = formatNumber(amount, currency || "usd");
  const formattedOpportunities = `${opportunity_listed.toLocaleString()}`;

  return (
    <>
      <div className="w-full bg-[#D7F4E4] border border-[#1B1B1B]/[10.2%] rounded-4xl px-3 py-7 flex justify-around text-[#003421]">
        {/* Total Opportunity Value */}
        <div className="flex gap-2">
          <span className="text-2xl font-medium select-none">{symbol}</span>
          <div className="flex flex-col">
            <span className="font-semibold">{formattedAmount}</span>
            <span className="text-xs">Total Opportunity Value</span>
          </div>
        </div>
        {/* Opportunity Listed */}
        <div className="flex gap-2.5">
          <BriefcaseBusinessIcon className="w-6 h-6" />
          <div className="flex flex-col">
            <span className="font-semibold">{formattedOpportunities}</span>
            <span className="text-xs">Opportunity Collected</span>
          </div>
        </div>
      </div>
    </>
  );
}
