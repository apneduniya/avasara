# PostHog Events Not Working - Debug Guide

## Issues Identified

### 1. **Missing Environment Variables** ⚠️ CRITICAL
PostHog requires these environment variables to be set:
- `NEXT_PUBLIC_POSTHOG_KEY` - Your PostHog project API key
- `NEXT_PUBLIC_POSTHOG_HOST` - Your PostHog host (defaults to `https://us.i.posthog.com` if not set)

**Check if they're set:**
```bash
# In your platform directory
cat .env | grep POSTHOG
```

If they're missing, add them to your `.env` file:
```env
NEXT_PUBLIC_POSTHOG_KEY=phc_your_key_here
NEXT_PUBLIC_POSTHOG_HOST=https://us.i.posthog.com
```

### 2. **PostHog Initialization Timing**
PostHog was being initialized in a `useEffect`, but components were trying to use it immediately. This has been fixed with proper initialization checks.

### 3. **No Initialization Checks**
Components were calling `posthog.capture()` without checking if PostHog was initialized, causing silent failures.

## Fixes Applied

1. ✅ **Updated `providers/index.tsx`**
   - Added proper initialization callback
   - Added default host fallback
   - Added development console warnings

2. ✅ **Updated `lib/posthog.tsx`**
   - Now uses safe capture utility
   - Properly checks if PostHog is loaded

3. ✅ **Created `lib/posthog-utils.ts`**
   - `safeCapture()` - Safely captures events only if PostHog is initialized
   - `safeIdentify()` - Safely identifies users
   - `safeReset()` - Safely resets sessions
   - `safeCaptureException()` - Safely captures exceptions
   - `isPostHogReady()` - Checks if PostHog is ready

## Next Steps

### Immediate Actions

1. **Verify Environment Variables**
   ```bash
   cd platform
   # Check if .env file exists
   ls -la .env
   
   # If it doesn't exist, create it
   touch .env
   
   # Add your PostHog credentials
   echo "NEXT_PUBLIC_POSTHOG_KEY=your_key_here" >> .env
   echo "NEXT_PUBLIC_POSTHOG_HOST=https://us.i.posthog.com" >> .env
   ```

2. **Restart Your Dev Server**
   After adding environment variables, restart Next.js:
   ```bash
   # Stop the current server (Ctrl+C)
   # Then restart
   npm run dev
   ```

3. **Check Browser Console**
   Open your browser's developer console and look for:
   - ✅ `PostHog initialized successfully` - Good!
   - ⚠️ `PostHog key not found...` - Environment variable missing
   - `[PostHog] Event not captured (not initialized): ...` - PostHog not ready yet

### Update Components (Optional but Recommended)

To prevent silent failures, update components to use the safe utilities:

**Before:**
```typescript
import posthog from "posthog-js";
posthog.capture("event_name", { ... });
```

**After:**
```typescript
import { safeCapture } from "@/lib/posthog-utils";
safeCapture("event_name", { ... });
```

Components that need updating:
- `components/common/form/waitlist-form.tsx`
- `components/common/form/invite-code-form.tsx`
- `components/common/form/onboarding-form.tsx`
- `components/common/cards/opportunity.tsx`
- `components/auth/google-sso.tsx`
- `components/common/profile/nav-dropdown-menu.tsx`
- `app/onboarding/page.tsx`
- `hooks/use-auth.tsx`
- `components/sections/dashboard/opportunities.tsx`

## Testing

1. **Check PostHog Initialization**
   - Open browser console
   - Look for initialization message
   - Check Network tab for requests to PostHog API

2. **Test Event Capture**
   - Perform an action (e.g., submit waitlist form)
   - Check console for `[PostHog] Event not captured...` messages
   - Check PostHog dashboard for events (may take a few seconds)

3. **Verify in PostHog Dashboard**
   - Go to your PostHog project
   - Check "Activity" or "Events" tab
   - Events should appear within 1-2 seconds

## Common Issues

### `ERR_BLOCKED_BY_CLIENT` Error ⚠️

This error means an ad blocker is blocking PostHog requests. **Solution: Reverse Proxy** (Already configured!)

The app now uses a reverse proxy through Next.js rewrites. PostHog requests go through `/ingest/` instead of directly to `us.i.posthog.com`, which bypasses ad blockers.

**How it works:**
- Requests to `/ingest/*` are proxied to `us.i.posthog.com/*`
- Ad blockers don't block your own domain
- PostHog is configured to use `/ingest` as the API host

**If you still see errors:**
1. Hard refresh your browser (Cmd+Shift+R / Ctrl+Shift+R)
2. Clear browser cache
3. Restart your dev server after the config changes

### Events still not showing?

1. **Ad Blockers**: Should be fixed with reverse proxy. If not:
   - Disable ad blockers temporarily to test
   - Check if the proxy is working (Network tab should show `/ingest/` requests)

2. **Wrong Host**: If using PostHog Cloud EU, use:
   ```env
   NEXT_PUBLIC_POSTHOG_HOST=https://eu.i.posthog.com
   ```

3. **Network Issues**: Check browser Network tab for failed requests to PostHog

4. **CORS Issues**: Shouldn't happen with PostHog Cloud, but check console for CORS errors

## Need Help?

Check PostHog's official docs: https://posthog.com/docs

