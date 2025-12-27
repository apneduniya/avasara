/**
 * Format large numbers into human-readable format with appropriate abbreviations
 * 
 * @param value - The number to format
 * @param currency - The currency code (e.g., "inr", "usd")
 * @param options - Formatting options
 * @returns Formatted number string
 * 
 * Examples:
 * - formatNumber(45953353664, "inr") → "4,595.34 Cr"
 * - formatNumber(45953353664, "usd") → "45.95B"
 * - formatNumber(251, "inr") → "251"
 * - formatNumber(1500000, "usd", { minThreshold: 1000000 }) → "1.50M" (starts from millions)
 */

import { MIN_THRESHOLD_FOR_ABBREVIATION } from "@/data/default";

interface FormatNumberOptions {
  decimals?: number;
  forceAbbreviation?: boolean;
  minThreshold?: number; // Minimum value to start abbreviating (e.g., 1000 for K, 1000000 for M)
}

export default function formatNumber(
  value: number,
  currency: string = "usd",
  options: FormatNumberOptions = {}
): string {
  const { decimals = 2, forceAbbreviation = false, minThreshold = MIN_THRESHOLD_FOR_ABBREVIATION } = options;
  
  // Handle invalid numbers
  if (isNaN(value) || !isFinite(value)) {
    return "0";
  }

  const absValue = Math.abs(value);
  const isNegative = value < 0;
  const sign = isNegative ? "-" : "";

  // For numbers below the threshold, just format with commas (no abbreviation)
  if (absValue < minThreshold && !forceAbbreviation) {
    return sign + absValue.toLocaleString("en-US");
  }

  // Indian numbering system (INR) - uses Lakhs and Crores
  if (currency.toLowerCase() === "inr") {
    if (absValue >= 10000000 && minThreshold <= 10000000) {
      // 1 Crore = 10,000,000
      const crores = absValue / 10000000;
      return sign + crores.toLocaleString("en-IN", {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
      }) + " Cr";
    } else if (absValue >= 100000 && minThreshold <= 100000) {
      // 1 Lakh = 100,000
      const lakhs = absValue / 100000;
      return sign + lakhs.toLocaleString("en-IN", {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
      }) + " L";
    } else if (absValue >= 1000 && minThreshold <= 1000) {
      // For thousands in INR, use K
      const thousands = absValue / 1000;
      return sign + thousands.toLocaleString("en-IN", {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
      }) + "K";
    }
  }

  // International numbering system (USD, EUR, etc.) - uses K, M, B, T
  if (absValue >= 1000000000000 && minThreshold <= 1000000000000) {
    // Trillions
    const trillions = absValue / 1000000000000;
    return sign + trillions.toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }) + "T";
  } else if (absValue >= 1000000000 && minThreshold <= 1000000000) {
    // Billions
    const billions = absValue / 1000000000;
    return sign + billions.toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }) + "B";
  } else if (absValue >= 1000000 && minThreshold <= 1000000) {
    // Millions
    const millions = absValue / 1000000;
    return sign + millions.toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }) + "M";
  } else if (absValue >= 1000 && minThreshold <= 1000) {
    // Thousands
    const thousands = absValue / 1000;
    return sign + thousands.toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }) + "K";
  }

  // For numbers below threshold or less than minimum abbreviation, format with commas
  return sign + absValue.toLocaleString("en-US");
}

/**
 * Parse a formatted currency string and reformat the number
 * 
 * @param formattedString - Currency string like "₹ 22,453" or "$1,000,000"
 * @param currency - The currency code (e.g., "inr", "usd")
 * @param options - Formatting options (same as formatNumber)
 * @returns Reformatted currency string
 * 
 * Examples:
 * - formatCurrencyString("₹ 45,953,353,664", "inr") → "₹ 4,595.34 Cr"
 * - formatCurrencyString("$1,500,000", "usd", { minThreshold: 1000000 }) → "$1.50M"
 * - formatCurrencyString("€500,000", "eur", { minThreshold: 1000000 }) → "€500,000"
 */
export function formatCurrencyString(
  formattedString: string | number | null | undefined,
  currency: string = "usd",
  options: FormatNumberOptions = {}
): string {
  // Handle null or undefined
  if (formattedString == null) {
    return "";
  }

  // If it's already a number, just format it
  if (typeof formattedString === "number") {
    return formatNumber(formattedString, currency, options);
  }

  // If it's not a string, return empty string
  if (typeof formattedString !== "string") {
    return "";
  }

  // Handle empty string
  if (formattedString.trim() === "") {
    return "";
  }

  // Extract currency symbol and number from the string
  // Handles formats like: "₹ 22,453", "$1,000", "€ 1.000,00", "1,000 €", etc.
  const symbolMatch = formattedString.match(/^([^\d\s]+)\s*/);
  const symbolAtEnd = formattedString.match(/\s*([^\d\s]+)$/);
  
  const currencySymbol = symbolMatch ? symbolMatch[1] : (symbolAtEnd ? symbolAtEnd[1] : "");
  const symbolPosition = symbolMatch ? "start" : "end";
  
  // Remove all non-digit characters except decimal separators
  // Handle both comma and dot as decimal separators
  const numberStr = formattedString.replace(/[^\d.,]/g, "");
  
  // Parse the number (handle both formats: 1,234.56 and 1.234,56)
  let parsedNumber: number;
  if (numberStr.includes(",") && numberStr.includes(".")) {
    // If both exist, determine which is decimal separator
    const lastComma = numberStr.lastIndexOf(",");
    const lastDot = numberStr.lastIndexOf(".");
    if (lastDot > lastComma) {
      // US format: 1,234.56
      parsedNumber = parseFloat(numberStr.replace(/,/g, ""));
    } else {
      // European format: 1.234,56
      parsedNumber = parseFloat(numberStr.replace(/\./g, "").replace(",", "."));
    }
  } else if (numberStr.includes(",")) {
    // Could be thousands separator or decimal separator
    const commaCount = (numberStr.match(/,/g) || []).length;
    const afterLastComma = numberStr.split(",").pop()?.length || 0;
    
    if (commaCount === 1 && afterLastComma <= 2) {
      // Likely decimal separator: 1234,56
      parsedNumber = parseFloat(numberStr.replace(",", "."));
    } else {
      // Likely thousands separator: 1,234,567
      parsedNumber = parseFloat(numberStr.replace(/,/g, ""));
    }
  } else {
    // No comma, just parse
    parsedNumber = parseFloat(numberStr);
  }

  if (isNaN(parsedNumber)) {
    return formattedString; // Return original if parsing fails
  }

  // Format the number
  const formattedNumber = formatNumber(parsedNumber, currency, options);

  // Reconstruct with currency symbol
  if (symbolPosition === "start") {
    return `${currencySymbol} ${formattedNumber}`;
  } else if (currencySymbol) {
    return `${formattedNumber} ${currencySymbol}`;
  } else {
    return formattedNumber;
  }
}

