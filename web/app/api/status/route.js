import { NextResponse } from 'next/server'

export async function GET() {
  return NextResponse.json({
    status: 'active',
    mode: process.env.ENGINE_API_URL ? 'connected' : 'demo',
    chains: ['ethereum', 'solana', 'bsc', 'arbitrum', 'base'],
    cex_feeds: ['binance'],
    version: '1.0.0',
    uptime: new Date().toISOString(),
  })
}
