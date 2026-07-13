import { NextResponse } from 'next/server'

const ENGINE_URL = process.env.ENGINE_API_URL || ''

export async function GET() {
  if (ENGINE_URL) {
    try {
      const res = await fetch(`${ENGINE_URL}/api/signals`, { next: { revalidate: 3 } })
      const data = await res.json()
      return NextResponse.json(data)
    } catch {
      return NextResponse.json([])
    }
  }
  return NextResponse.json([])
}
