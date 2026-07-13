import { NextResponse } from 'next/server'

const ENGINE_URL = process.env.NEXT_PUBLIC_ENGINE_API_URL || ''

export const revalidate = 0

export async function GET(request) {
  if (ENGINE_URL) {
    try {
      const params = request.nextUrl.searchParams.toString()
      const url = `${ENGINE_URL}/api/signals${params ? `?${params}` : ''}`
      const res = await fetch(url, { cache: 'no-store' })
      const data = await res.json()
      return NextResponse.json(data)
    } catch (e) {
      return NextResponse.json({ signals: [], total: 0, error: String(e) })
    }
  }
  return NextResponse.json({ signals: [], total: 0 })
}
