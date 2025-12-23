# PostHog post-wizard report

The wizard has completed a deep integration of PostHog analytics into your Next.js Avasara platform. The integration uses the modern `instrumentation-client.ts` approach (recommended for Next.js 15.3+), capturing key conversion events, user engagement signals, and churn indicators throughout the user journey.

## Integration Summary

- **PostHog JS SDK** (`posthog-js@1.310.1`) installed via npm
- **Environment variables** configured in `.env` with `NEXT_PUBLIC_POSTHOG_KEY` and `NEXT_PUBLIC_POSTHOG_HOST`
- **Client-side initialization** via `instrumentation-client.ts` with automatic pageview capture, error tracking, and debug mode in development
- **User identification** implemented in onboarding completion to link anonymous sessions with authenticated users
- **Error tracking** enabled with `capture_exceptions: true` and manual `captureException()` calls in catch blocks
- **Session reset** implemented on logout to properly handle multi-user scenarios

## Events Tracked

| Event Name                     | Description                                                                    | File Path                                                               |
| ------------------------------ | ------------------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| `waitlist_signup_submitted`    | User submits email to join the waitlist - top of conversion funnel             | `components/common/form/waitlist-form.tsx`                              |
| `invite_code_submitted`        | User submits an invite code to unlock access - conversion event                | `components/common/form/invite-code-form.tsx`                           |
| `google_sso_clicked`           | User clicks the Google SSO button to sign in - authentication funnel           | `components/auth/google-sso.tsx`                                        |
| `onboarding_step_completed`    | User completes a step in the onboarding process (professional status, skills)  | `app/onboarding/page.tsx`                                               |
| `onboarding_completed`         | User successfully completes the entire onboarding flow - key conversion event  | `app/onboarding/page.tsx`, `components/common/form/onboarding-form.tsx` |
| `opportunity_viewed`           | User clicks 'View' button to see full opportunity details - engagement event   | `components/common/cards/opportunity.tsx`                               |
| `opportunity_liked`            | User likes an opportunity - positive engagement signal                         | `components/common/cards/opportunity.tsx`                               |
| `opportunity_disliked`         | User dislikes an opportunity - negative engagement signal for feed improvement | `components/common/cards/opportunity.tsx`                               |
| `user_logout`                  | User logs out of the platform - potential churn signal                         | `components/common/profile/nav-dropdown-menu.tsx`                       |
| `delivery_channel_selected`    | User selects notification delivery channel (Telegram/Email) during onboarding  | `app/onboarding/page.tsx`, `components/common/form/onboarding-form.tsx` |
| `skill_selected`               | User selects a skill during onboarding - personalization signal                | `app/onboarding/page.tsx`, `components/common/form/onboarding-form.tsx` |
| `professional_status_selected` | User selects their professional status during onboarding                       | `app/onboarding/page.tsx`, `components/common/form/onboarding-form.tsx` |

## Files Modified

1. **`instrumentation-client.ts`** (new) - PostHog client-side initialization
2. **`.env`** - Added PostHog environment variables
3. **`components/common/form/waitlist-form.tsx`** - Waitlist signup tracking
4. **`components/common/form/invite-code-form.tsx`** - Invite code submission tracking
5. **`components/auth/google-sso.tsx`** - Google SSO click tracking
6. **`app/onboarding/page.tsx`** - Onboarding step and completion tracking
7. **`components/common/form/onboarding-form.tsx`** - Onboarding form submission tracking
8. **`components/common/cards/opportunity.tsx`** - Opportunity engagement tracking (view, like, dislike)
9. **`components/common/profile/nav-dropdown-menu.tsx`** - User logout tracking with session reset

## Next steps

We've built some insights and a dashboard for you to keep an eye on user behavior, based on the events we just instrumented:

### Dashboard

- **Analytics basics**: [https://us.posthog.com/project/271625/dashboard/938736](https://us.posthog.com/project/271625/dashboard/938736)

### Insights

- **Onboarding Funnel**: [https://us.posthog.com/project/271625/insights/fcTBqlQw](https://us.posthog.com/project/271625/insights/fcTBqlQw) - Tracks user progression through signup and onboarding
- **Opportunity Engagement**: [https://us.posthog.com/project/271625/insights/im52r2ia](https://us.posthog.com/project/271625/insights/im52r2ia) - Tracks views, likes, and dislikes of opportunities
- **Waitlist Signups**: [https://us.posthog.com/project/271625/insights/oWsqSrbI](https://us.posthog.com/project/271625/insights/oWsqSrbI) - Tracks waitlist signup attempts
- **User Churn - Logouts**: [https://us.posthog.com/project/271625/insights/a6bkl8Ly](https://us.posthog.com/project/271625/insights/a6bkl8Ly) - Tracks logout events as a churn indicator
- **Skill Selection Distribution**: [https://us.posthog.com/project/271625/insights/aXgD2IlG](https://us.posthog.com/project/271625/insights/aXgD2IlG) - Shows which skills users select most during onboarding

## Additional Recommendations

1. **Session Replay**: PostHog session replay is automatically enabled. Consider configuring sampling rates for production.
2. **Feature Flags**: Use PostHog feature flags for A/B testing new features.
3. **Reverse Proxy**: Consider setting up a reverse proxy through Next.js rewrites to avoid ad blockers (see PostHog docs).
4. **Server-side tracking**: For critical business events, consider adding server-side PostHog tracking using `posthog-node`.
