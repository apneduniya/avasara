# iOS Safari OAuth Fix - Implementation Guide

## Changes Made

### 1. Server-Side Auth Configuration (`lib/auth.ts`)
Added critical production configuration:
- ✅ `baseURL` - Explicit server URL for OAuth redirects
- ✅ `trustedOrigins` - Allowed origins for OAuth callbacks
- ✅ `redirectURI` - Explicit Google OAuth redirect URI
- ✅ Session cookie configuration for better mobile compatibility
- ✅ Advanced cookie settings

### 2. Client-Side Updates
- ✅ Dynamic `baseURL` using `window.location.origin` (`lib/auth-client.ts`)
- ✅ Explicit `redirect: true` in Google SSO component (`components/auth/google-sso.tsx`)

## Required Environment Variables

### Production Environment
Make sure these are set in your deployment platform (Vercel/Netlify/etc.):

```bash
NEXT_PUBLIC_APP_URL=https://yourdomain.com
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
```

### Local Development
```bash
NEXT_PUBLIC_APP_URL=http://localhost:3000
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
```

## Google Cloud Console Configuration

### 1. Navigate to Google Cloud Console
- Go to: https://console.cloud.google.com/apis/credentials
- Select your OAuth 2.0 Client ID

### 2. Update Authorized JavaScript Origins
Add your production domain:
```
https://yourdomain.com
```

### 3. Update Authorized Redirect URIs
Add these exact URIs:
```
https://yourdomain.com/api/auth/callback/google
http://localhost:3000/api/auth/callback/google  (for local testing)
```

⚠️ **CRITICAL**: The redirect URI must match EXACTLY (including `/api/auth/callback/google`)

## Testing Checklist

### Before Deployment
- [ ] Environment variable `NEXT_PUBLIC_APP_URL` is set in production
- [ ] Google OAuth redirect URIs are configured correctly
- [ ] Google OAuth credentials are using correct Client ID and Secret

### After Deployment
- [ ] Test OAuth on desktop Safari
- [ ] Test OAuth on iOS Safari (iPhone/iPad)
- [ ] Test OAuth on Chrome mobile
- [ ] Check browser console for errors (use Safari Remote Debugging)

## iOS Safari Remote Debugging

To see actual errors on iOS Safari:

1. On Mac: Enable **Develop** menu in Safari preferences
2. Connect iPhone via USB
3. Open your site on iPhone Safari
4. On Mac: **Develop** > **[Your iPhone]** > **[Your Site]**
5. Check Console and Network tabs for errors

## Common Issues & Solutions

### Issue 1: "Redirect URI mismatch"
**Solution**: Verify redirect URI in Google Console matches exactly:
```
https://yourdomain.com/api/auth/callback/google
```

### Issue 2: OAuth popup blocked
**Solution**: Now using `redirect: true` which forces full-page redirect (no popups)

### Issue 3: "Invalid origin"
**Solution**: Ensure `NEXT_PUBLIC_APP_URL` matches your actual domain

### Issue 4: Cookies not working
**Solution**: Ensure your domain uses HTTPS in production (not HTTP)

## Deployment Steps

1. **Set environment variables** in your hosting platform
2. **Deploy the updated code**
3. **Verify Google OAuth Console settings**
4. **Test on iOS Safari**
5. **Monitor for errors** using remote debugging if needed

## Support

If issues persist after following this guide:

1. Check browser console for specific error messages
2. Verify all environment variables are set correctly
3. Confirm Google OAuth Console configuration matches exactly
4. Test with Safari Remote Debugging enabled
5. Check that HTTPS is working (no mixed content warnings)

---

**Last Updated**: December 24, 2025

