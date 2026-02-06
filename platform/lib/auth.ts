import { betterAuth } from "better-auth";
import { Pool } from "pg";
import { telegram } from "better-auth-telegram";

const config = {
  user: "doadmin",
  password: process.env.PG_PASSWORD || "",
  host: "db-postgresql-nyc3-71827-do-user-30928862-0.i.db.ondigitalocean.com",
  port: 25061,
  database: "avasara-pool",
  ssl: {
    rejectUnauthorized: true,
    ca: process.env.PG_CA || ``,
  },
};

export const auth = betterAuth({
  database: new Pool({
    ...config,
  }),
  baseURL: process.env.NEXT_PUBLIC_APP_URL || "http://localhost:3000",
  trustedOrigins: [
    process.env.NEXT_PUBLIC_APP_URL || "http://localhost:3000",
    "https://www.useavasara.com"
  ],
  plugins: [
    telegram({
      botToken: process.env.TELEGRAM_BOT_TOKEN as string,
      botUsername: process.env.NEXT_PUBLIC_TELEGRAM_BOT_USERNAME as string,
    }),
  ],
  socialProviders: {
    google: {
      accessType: "offline",
      prompt: "select_account consent",
      clientId: process.env.GOOGLE_CLIENT_ID as string,
      clientSecret: process.env.GOOGLE_CLIENT_SECRET as string,
    },
  },
  session: {
    cookieCache: {
      enabled: true,
      maxAge: 5 * 60, // 5 minutes 
    },
    expiresIn: 60 * 60 * 24 * 7 * 4,
    updateAge: 60 * 60 * 24 * 7, 
  },
  advanced: {
    cookiePrefix: "better-auth",
    crossSubDomainCookies: {
      enabled: false, // Disable cross-subdomain cookies to prevent security issues
    },
  },
});
