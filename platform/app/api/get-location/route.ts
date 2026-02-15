import { geolocation } from '@vercel/functions'
import type { NextRequest } from 'next/server'
import { NextResponse } from 'next/server'


export async function GET(request: NextRequest) {
  try {
    const { city, country, latitude, longitude } = geolocation(request)
    
    return NextResponse.json({
      success: true,
      city: city || null,
      country: country || null,
      latitude: latitude || null,
      longitude: longitude || null,
    })
  } catch (error) {
    console.error('Error getting location:', error)
    return NextResponse.json(
      {
        success: false,
        city: null,
        country: null,
        error: 'Failed to get location',
      },
      { status: 500 }
    )
  }
}

