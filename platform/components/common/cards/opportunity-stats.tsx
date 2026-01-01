"use client";

import { BriefcaseBusinessIcon } from "lucide-react";
import { useOpportunityStats } from "@/hooks/use-opportunity-stats";
import { useAuth } from "@/hooks/use-auth";
import { useCountryFromIP } from "@/hooks/use-country-from-ip";
import { Skeleton } from "@/components/ui/skeleton";
import formatNumber from "@/utils/format-number";
import { getCurrencyFromCountry } from "@/utils/country-to-currency";


export default function OpportunityStatsCard() {
  const { user } = useAuth();
  const { country: detectedCountry } = useCountryFromIP();
  
  // Priority: preferred_currency > user profile country > IP-detected country > USD fallback
  const getCurrency = () => {
    if (user?.preferred_currency) return user.preferred_currency;
    if (user?.country) return getCurrencyFromCountry(user.country);
    if (detectedCountry) return getCurrencyFromCountry(detectedCountry);
    return "usd";
  };
  
  const currency = getCurrency();
  const { stats } = useOpportunityStats(currency);

  if (!stats) return <Skeleton className="w-full h-22 rounded-4xl" />;

  const { symbol, amount } = stats.total_opportunity_value;
  const { opportunity_listed } = stats;

  const formattedAmount = formatNumber(amount, currency);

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
            <span className="font-semibold">{opportunity_listed}</span>
            <span className="text-xs">Opportunity Collected</span>
          </div>
        </div>
      </div>
    </>
  );
}
