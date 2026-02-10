import { ImageResponse } from 'next/og';
import basicInfo from '@/data/basic.json';
import truncateString from '@/utils/truncate-string';

export const runtime = 'edge';

const APP_URL = process.env.NEXT_PUBLIC_APP_URL || 'https://useavasara.com';
const ASSET_URL = `${APP_URL}/assets`;

// --- Helpers ---

async function loadGoogleFont(family: string, weight: number, text: string) {
  const API = `https://fonts.googleapis.com/css2?family=${family}:wght@${weight}&text=${encodeURIComponent(text)}`;
  const css = await (await fetch(API)).text();
  const resource = css.match(/src: url\((.+)\) format\('(opentype|truetype)'\)/);
  if (!resource) return null;
  const res = await fetch(resource[1]);
  return res.arrayBuffer();
}

const resolveUrl = (url: string | null, fallback: string): string => {
  if (!url) return fallback;
  if (/^https?:\/\//i.test(url)) return url;
  return new URL(url.startsWith('/') ? url : `/${url}`, APP_URL).toString();
};

// --- Main Handler ---

export async function GET(request: Request) {
  try {
    const { searchParams } = new URL(request.url);

    // 1. Extract parameters matching the call site in [slug]/page.tsx
    const title = truncateString(decodeURIComponent(searchParams.get('title') || ''), 80);
    const type = searchParams.get('type')?.toLowerCase() || 'opportunity';
    const company = truncateString(searchParams.get('company') || '', 24);
    const reward = searchParams.get('reward') || '';
    const logo = resolveUrl(searchParams.get('logo'), `${ASSET_URL}/logo.png`);

    // 2. Background and Icon Mapping
    const bgColors = ['#FFFBEB', '#FAFAF9', '#ECFDF5', '#EFF6FF', '#EEF2FF'];
    const bgColor = bgColors[Math.floor(Math.random() * bgColors.length)];

    const typeIcon = (() => {
      switch (type) {
        case 'job':
        case 'internship':
        case 'freelance':
        case 'bounty':
          return 'briefcase-02.svg';
        case 'project':
          return 'permanent-job.svg';
        case 'hackathon':
        case 'events':
          return 'user-group-02.svg';
        case 'scholarship':
        case 'fellowship':
          return 'graduation-scroll.svg';
        case 'grant':
          return 'bank.svg';
        default:
          return 'briefcase-02.svg';
      }
    })();

    // 3. Load Fonts
    const allText = `${title}${type}${company}${reward}${basicInfo.name}`;
    const [fontRubikBold, fontInterMedium] = await Promise.all([
      loadGoogleFont('Rubik', 700, allText),
      loadGoogleFont('Inter', 500, allText),
    ]);

    return new ImageResponse(
      (
        <div
          style={{
            height: '100%',
            width: '100%',
            display: 'flex',
            backgroundColor: '#ffffff',
          }}
        >
          {/* Left Column: Brand/Logo Section */}
          <div
            style={{
              backgroundColor: bgColor,
              height: '100%',
              width: '32%',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              borderRight: '1px solid #f1f5f9',
            }}
          >
            <div
              style={{
                display: 'flex',
                padding: '20px',
              }}
            >
              <img
                src={logo}
                alt="Logo"
                width={160}
                height={160}
                style={{ objectFit: 'contain', borderRadius: '4px' }}
              />
            </div>
          </div>

          {/* Right Column: Content Section */}
          <div
            style={{
              height: '100%',
              width: '68%',
              display: 'flex',
              flexDirection: 'column',
              padding: '60px 70px',
              justifyContent: 'space-between',
            }}
          >
            {/* Top: Type and Title */}
            <div style={{ display: 'flex', flexDirection: 'column' }}>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: '40px' }}>
                <img
                  src={`${ASSET_URL}/icons/${typeIcon}`}
                  width={32}
                  height={32}
                  alt="icon"
                />
                <span
                  style={{
                    fontSize: 24,
                    marginLeft: '12px',
                    color: '#64748b',
                    fontWeight: 500,
                    fontFamily: 'Inter',
                    textTransform: 'uppercase',
                    letterSpacing: '0.05em',
                  }}
                >
                  {type}
                </span>
              </div>

              <div
                style={{
                  fontSize: 60,
                  fontWeight: 700,
                  color: '#0f172a',
                  lineHeight: 1.1,
                  fontFamily: 'Rubik',
                  letterSpacing: '-0.03em',
                }}
              >
                {title}
              </div>
            </div>

            {/* Bottom: Reward and Sponsor */}
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'flex-end',
                width: '100%',
              }}
            >
              <div style={{ display: 'flex', flexDirection: 'column', justifyContent: 'flex-end' }}>
                {reward && (
                  <div style={{ display: 'flex', alignItems: 'center' }}>
                    <span style={{ fontSize: 48, fontWeight: 700, color: '#00a63a', fontFamily: 'Rubik' }}>
                      {reward}
                    </span>
                  </div>
                )}
              </div>

              {company && (
                <div style={{ display: 'flex', alignItems: 'center' }}>
                  <span style={{ fontSize: 24, color: '#64748b', marginRight: '8px', fontFamily: 'Inter' }}>
                    by {company}
                  </span>
                </div>
              )}
            </div>
          </div>
        </div>
      ),
      {
        width: 1200,
        height: 630,
        fonts: [
          ...(fontInterMedium ? [{ name: 'Inter', data: fontInterMedium, weight: 500 as const, style: 'normal' as const }] : []),
          ...(fontRubikBold ? [{ name: 'Rubik', data: fontRubikBold, weight: 700 as const, style: 'normal' as const }] : []),
        ],
      },
    );
  } catch (e: any) {
    console.error(`OG Error: ${e.message}`);
    return new Response('Failed to generate image', { status: 500 });
  }
}
