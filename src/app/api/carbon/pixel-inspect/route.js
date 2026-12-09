import { NextResponse } from 'next/server';
import { inspectPixelWithCopernicus } from '../../../../lib/copernicusServer';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

const FASTAPI_BACKEND_URL = (process.env.FASTAPI_BACKEND_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '');

async function tryFastApiPixelInspect(body, authHeader) {
  try {
    let resolvedAuth = authHeader || '';
    if (!resolvedAuth) {
      const sessRes = await fetch(`${FASTAPI_BACKEND_URL}/api/esg/demo/session`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: AbortSignal.timeout(2500),
      });
      if (sessRes.ok) {
        const sess = await sessRes.json();
        if (sess?.access_token) {
          resolvedAuth = `Bearer ${sess.access_token}`;
        }
      }
    }

    if (!resolvedAuth) return null;

    const res = await fetch(`${FASTAPI_BACKEND_URL}/api/carbon/pixel-inspect`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: resolvedAuth,
      },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(25_000),
    });

    if (!res.ok) return null;
    const data = await res.json();
    // Only prefer FastAPI result when it actually returned live verified Copernicus CDSE EO data
    if (data?.data_source === 'copernicus_cdse_live' && data?.eo_pixel_verified === true) {
      return data;
    }
    return null;
  } catch {
    return null;
  }
}

export async function POST(request) {
  let payload;
  try {
    payload = await request.json();
  } catch {
    return NextResponse.json({ detail: 'Invalid JSON request body.' }, { status: 400 });
  }

  const lat = Number(payload?.lat);
  const lng = Number(payload?.lng);
  if (!Number.isFinite(lat) || !Number.isFinite(lng) || lat < -90 || lat > 90 || lng < -180 || lng > 180) {
    return NextResponse.json({ detail: 'Valid numeric lat (-90..90) and lng (-180..180) are required.' }, { status: 400 });
  }

  const authHeader = request.headers.get('authorization') || '';

  // 1. Prefer local/configured FastAPI ML + Copernicus pipeline when running and live
  const fastApiData = await tryFastApiPixelInspect(payload, authHeader);
  if (fastApiData) {
    return NextResponse.json(fastApiData, { status: 200 });
  }

  // 2. Directly query Copernicus Data Space Ecosystem (CDSE) server-side so Next.js works standalone
  const cdseResult = await inspectPixelWithCopernicus(lat, lng, {
    startDate: typeof payload?.start_date === 'string' ? payload.start_date : undefined,
    endDate: typeof payload?.end_date === 'string' ? payload.end_date : undefined,
  });

  if (cdseResult.ok) {
    return NextResponse.json(cdseResult.data, { status: 200 });
  }

  return NextResponse.json(
    { detail: cdseResult.error || 'Copernicus CDSE pixel inspection unavailable.' },
    { status: cdseResult.status || 503 }
  );
}
