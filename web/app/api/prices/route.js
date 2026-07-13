import { NextResponse } from 'next/server'

const ENGINE_URL = process.env.NEXT_PUBLIC_ENGINE_API_URL || ''

export const revalidate = 0

export async function GET() {
  if (ENGINE_URL) {
    try {
      const res = await fetch(`${ENGINE_URL}/api/prices`, { cache: 'no-store' })
      const data = await res.json()
      return NextResponse.json(data)
    } catch (e) {
      return NextResponse.json({ error: String(e) })
    }
  }
  return NextResponse.json({})
}
