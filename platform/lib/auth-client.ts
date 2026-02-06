import { createAuthClient } from "better-auth/react";
import { telegramClient } from "better-auth-telegram/client";

// Use current origin when in browser, fallback to env var or localhost
const getBaseURL = () => {
  if (typeof window !== "undefined") {
    return window.location.origin;
  }
  return process.env.NEXT_PUBLIC_API_URL || "http://localhost:3000";
};

export const authClient = createAuthClient({
  /** The base URL of the server (optional if you're using the same domain) */
  baseURL: getBaseURL(),
  plugins: [telegramClient()],
});
