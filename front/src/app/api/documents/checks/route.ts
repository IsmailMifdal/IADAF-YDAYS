/**
 * Stored pre-check results of the user's documents — GET /api/documents/checks?ids=a,b
 *
 * ai-service keeps the latest result of each pre-check, so a reload shows
 * them again; it only returns the results of the signed-in user's documents.
 */

import { NextResponse } from "next/server";

import { auth } from "../../../../auth";
import { GATEWAY_URL, backendAuthHeaders } from "../../../lib/aiService";

export const runtime = "nodejs";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
// A pack holds a handful of pieces.
const MAX_IDS = 50;

export async function GET(request: Request) {
  const session = await auth();
  const userId = session?.user?.id;
  if (!userId) return NextResponse.json([], { status: 401 });

  const ids = (new URL(request.url).searchParams.get("ids") ?? "")
    .split(",")
    .filter((id) => UUID.test(id))
    .slice(0, MAX_IDS);
  if (ids.length === 0) return NextResponse.json([]);

  try {
    const res = await fetch(`${GATEWAY_URL}/api/ai/documents/checks?ids=${ids.join(",")}`, {
      headers: await backendAuthHeaders(userId),
      signal: AbortSignal.timeout(10_000),
    });
    // No stored result is no reason to fail the page: it shows none.
    if (!res.ok) return NextResponse.json([]);
    return NextResponse.json(await res.json(), { headers: { "Cache-Control": "private, no-store" } });
  } catch {
    return NextResponse.json([]);
  }
}
