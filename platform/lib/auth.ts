import { betterAuth } from "better-auth";
import { Pool } from "pg";

const config = {
  user: "avnadmin",
  password: "AVNS_1XYl9rTX2cUKkgO7BnR",
  host: "avasara-avasara.k.aivencloud.com",
  port: 15988,
  database: "defaultdb",
  ssl: {
    rejectUnauthorized: true,
    ca: `-----BEGIN CERTIFICATE-----
MIIETTCCArWgAwIBAgIUHX6WOHe7Tt9IPzwsYAD/ukTEIO8wDQYJKoZIhvcNAQEM
BQAwQDE+MDwGA1UEAww1ZTY1MTQ4NzEtYWJlYi00Y2UxLTgzNzMtZmYyYjFiM2Vk
Y2FkIEdFTiAxIFByb2plY3QgQ0EwHhcNMjUwNDEwMTAyMTU2WhcNMzUwNDA4MTAy
MTU2WjBAMT4wPAYDVQQDDDVlNjUxNDg3MS1hYmViLTRjZTEtODM3My1mZjJiMWIz
ZWRjYWQgR0VOIDEgUHJvamVjdCBDQTCCAaIwDQYJKoZIhvcNAQEBBQADggGPADCC
AYoCggGBAM3+7I7apkeUO9g9UBwYrDjcj0tDk5EU9c8lashLsfkNLfjlTAYQVQR5
VshSTyDzQCT6KvKwW/kZaX/dQKS7okYCjIDrRSFeo0Ys8sDpy67zacWrFTFI7GU1
gsW9ZgleCelDe9X+eO3f2zwqWqVZvxAhCmruh+ftbopQmJdzbUApyIPL4V13nDJb
p2PQBaU4Rn5jrQ5SZMKUDU5nLhslVwVkDlvdVeMC8l6WwESlgCsnchAAF2730h9/
FKWIzVu4wyNeuP8Xuv5MAZI1ks5a/IlSrGuxyXbOUW7ol5Yvs8EZgRyGMfaV7RDL
6ZfAp6LhBQEL3IofAhOqH9e8enQpEspK/uOrsZuPQOrIDGTz4Wfu3hUCjRthlY5X
nGmHvLiRO7QOiYNubNkDASJxpFx2cJbiYxfEf1Yj6Ficl702boPe9FTyorpmLpMb
3s/rDWVfn0yv5YIomeig+gzFMU8FaSFI6yrCeEn/Kd7eWUtlOUXPfzEt61pgwILG
ofNev6DSnwIDAQABoz8wPTAdBgNVHQ4EFgQUDhSpJ7RQDLAz3106pbJGOKddegAw
DwYDVR0TBAgwBgEB/wIBADALBgNVHQ8EBAMCAQYwDQYJKoZIhvcNAQEMBQADggGB
ABvhDspHp3kpuFaRSDU802/H9cVIoj9Damj5t+kECXicJwPekdkswZKtkFU1VG2u
GnWcyauLGF/+l4VsfReSHec8dDIg71msRJ86WQzt2ensmR8g1YrbCCoYzmnVCDvB
8qoQ+sUNbiAqh5M84vyxw7xDM/+acm6SigRxhOGCwPsdiHqfKENiRhuSehDPTcuG
OrHXD/+ZdWJhw7onbyuwrUyAi/haemjN8eo5vLcQxhxySchfz7/SvQbmnh3YdO+T
jBLraoPckwvHLgNXm4QjLA41e294LWiBFDZw47tyoteQqt6Qsh2hxIr3Ri27PWFs
Rpn2wu6HJX6Ds3VEOKrNnvDKLf/iPxp/OUtd+tYWijEyTW4MagHI9xU1QpCsUmtF
0DRP9qEp7s0tHyMOa9qJbkiNrgAVy6bmzYXTmIc+JaK0l3bk43MYC6B00Q00gsmj
wdvbrYO7w1fYCiS+mnjEhej+LqgBbqEXkNwX+UjByqEVR3rHE8IxiEV6iVFO07eE
Jg==
-----END CERTIFICATE-----`,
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
  rateLimit: {
    window: 60,
    max: 10,
  },
});
