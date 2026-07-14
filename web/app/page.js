'use client'

import { useState, useEffect, useCallback, useRef } from 'react'

const DEMO_SIGNALS = [
  { id: '1', type: 'whale', chain: 'ethereum', symbol: 'ETH', side: 'buy', entry_price: 3450.50, target_price: 3520.00, stop_loss: 3410.00, confidence: 82, reason: 'Whale transfer 15,234 ETH ($52.6M) to Binance', value_usd: 52600000, created_at: new Date().toISOString() },
  { id: '2', type: 'price_spike', chain: 'solana', symbol: 'SOL', side: 'sell', entry_price: 178.20, target_price: 172.50, stop_loss: 181.00, confidence: 71, reason: 'Price spike +1.2% in 30s on Binance', value_usd: 0, created_at: new Date(Date.now() - 60000).toISOString() },
  { id: '3', type: 'whale', chain: 'bsc', symbol: 'BNB', side: 'buy', entry_price: 587.30, target_price: 602.00, stop_loss: 580.00, confidence: 78, reason: 'Whale transfer 8,500 BNB ($5M) to DeFi protocol', value_usd: 5000000, created_at: new Date(Date.now() - 180000).toISOString() },
  { id: '4', type: 'arbitrage', chain: 'base', symbol: 'ETH', side: 'buy', entry_price: 3448.00, target_price: 3465.00, stop_loss: 3442.00, confidence: 65, reason: 'DEX price disparity detected 0.3% across Uniswap pools', value_usd: 0, created_at: new Date(Date.now() - 300000).toISOString() },
  { id: '5', type: 'whale', chain: 'arbitrum', symbol: 'ARB', side: 'sell', entry_price: 1.24, target_price: 1.18, stop_loss: 1.27, confidence: 74, reason: 'Whale unlocked 2.1M ARB from vesting contract', value_usd: 2604000, created_at: new Date(Date.now() - 600000).toISOString() },
]

const DEMO_PRICES = {
  BTCUSDT: { price: 67542.30, change: 1.24, high24: 68100, low24: 66200 },
  ETHUSDT: { price: 3450.50, change: 0.85, high24: 3490, low24: 3390 },
  SOLUSDT: { price: 178.20, change: 2.31, high24: 181, low24: 172 },
  BNBUSDT: { price: 587.30, change: -0.42, high24: 595, low24: 578 },
  ARBUSDT: { price: 1.24, change: -1.15, high24: 1.28, low24: 1.21 },
  OPUSDT: { price: 2.87, change: 0.56, high24: 2.92, low24: 2.80 },
}

function classNames(...classes) {
  return classes.filter(Boolean).join(' ')
}

function StatusDot({ status }) {
  const colors = { active: 'bg-neon-green', warning: 'bg-neon-orange', offline: 'bg-neon-red' }
  return <span className={classNames('inline-block w-2 h-2 rounded-full animate-pulse', colors[status] || colors.offline)} />
}

function formatMoney(n) {
  if (!n) return '$0'
  if (n >= 1e9) return `$${(n / 1e9).toFixed(2)}B`
  if (n >= 1e6) return `$${(n / 1e6).toFixed(2)}M`
  if (n >= 1e3) return `$${(n / 1e3).toFixed(1)}K`
  return `$${n.toFixed(2)}`
}

function formatTime(iso) {
  const d = new Date(iso)
  const now = new Date()
  const diff = (now - d) / 1000
  if (diff < 60) return `${Math.floor(diff)}s ago`
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
  return d.toLocaleTimeString()
}

function ChainIcon({ chain }) {
  const icons = {
    ethereum: '⟠',
    solana: '◎',
    bsc: '◆',
    arbitrum: '◈',
    base: '⬡',
  }
  const colors = {
    ethereum: 'text-blue-400',
    solana: 'text-purple-400',
    bsc: 'text-yellow-400',
    arbitrum: 'text-blue-300',
    base: 'text-blue-500',
  }
  return <span className={classNames('text-lg mr-1', colors[chain])}>{icons[chain] || '⬡'}</span>
}

export default function Dashboard() {
  const [signals, setSignals] = useState(DEMO_SIGNALS)
  const [prices, setPrices] = useState(DEMO_PRICES)
  const [engineStatus, setEngineStatus] = useState('active')
  const [activeTab, setActiveTab] = useState('signals')
  const [search, setSearch] = useState('')
  const [isLive, setIsLive] = useState(false)
  const [mounted, setMounted] = useState(false)

  useEffect(() => { setMounted(true) }, [])

  const fetchData = useCallback(async () => {
    try {
      const [signalsRes, pricesRes] = await Promise.allSettled([
        fetch(`/api/signals`).then(r => r.json()),
        fetch(`/api/prices`).then(r => r.json()),
      ])

      if (signalsRes.status === 'fulfilled' && signalsRes.value && 'signals' in signalsRes.value) {
        setIsLive(true)
        if (signalsRes.value.signals?.length) {
          setSignals(signalsRes.value.signals)
        }
      }
      if (pricesRes.status === 'fulfilled') {
        const pd = pricesRes.value
        if (pd && !pd.error && typeof pd === 'object' && Object.keys(pd).length) {
          setIsLive(true)
          const hasDetails = Object.values(pd).some(v => v && typeof v === 'object' && 'price' in v)
          if (!hasDetails) {
            const formatted = {}
            for (const [sym, val] of Object.entries(pd)) {
              formatted[sym] = { price: val, change: 0, high24: val, low24: val }
            }
            setPrices(formatted)
          } else {
            setPrices(pd)
          }
        }
      }
    } catch {}
  }, [])

  useEffect(() => {
    fetchData()
    const interval = setInterval(fetchData, 2000)
    return () => clearInterval(interval)
  }, [fetchData])

  const filteredSignals = signals.filter(s =>
    s.symbol.toLowerCase().includes(search.toLowerCase()) ||
    s.chain.toLowerCase().includes(search.toLowerCase()) ||
    s.type.toLowerCase().includes(search.toLowerCase()) ||
    s.reason.toLowerCase().includes(search.toLowerCase())
  )

  const activeSignals = signals.filter(s => new Date(s.created_at) > new Date(Date.now() - 300000)).length
  const whaleCount = signals.filter(s => s.type === 'whale' && s.value_usd > 1e6).length
  const avgConfidence = signals.length ? Math.round(signals.reduce((a, s) => a + s.confidence, 0) / signals.length) : 0
  const totalValueTracked = signals.reduce((a, s) => a + s.value_usd, 0)

  const chainData = signals.reduce((acc, s) => {
    acc[s.chain] = (acc[s.chain] || 0) + 1
    return acc
  }, {})

  if (!mounted) return null

  return (
    <div className="min-h-screen">
      {/* Header */}
      <header className="glass border-b border-white/5 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <div className="w-8 h-8 bg-gradient-to-br from-neon-blue to-neon-purple rounded-lg flex items-center justify-center text-white font-bold text-sm">MT</div>
                <div>
                  <h1 className="text-sm font-semibold text-white">Mempool Trader</h1>
                  <p className="text-[10px] text-text-secondary -mt-0.5">Multi-Chain Whale Monitor</p>
                </div>
              </div>
              <div className="hidden sm:flex items-center space-x-1 ml-6">
                <StatusDot status={engineStatus} />
                <span className="text-xs text-text-secondary">
                  {engineStatus === 'active' ? 'Engine Active' : engineStatus === 'warning' ? 'Degraded' : 'Demo Mode'}
                </span>
              </div>
            </div>
            <div className="flex items-center space-x-3">
              <nav className="hidden md:flex items-center space-x-1 bg-dark-800 rounded-lg p-0.5">
                {['signals', 'prices', 'chains'].map(tab => (
                  <button
                    key={tab}
                    onClick={() => setActiveTab(tab)}
                    className={classNames(
                      'px-3 py-1.5 text-xs font-medium rounded-md transition-all capitalize',
                      activeTab === tab
                        ? 'bg-dark-600 text-white shadow-sm'
                        : 'text-text-secondary hover:text-white'
                    )}
                  >
                    {tab}
                  </button>
                ))}
              </nav>
              <a
                href="https://github.com/Maison-V/crypto-mempool-trader"
                target="_blank"
                rel="noopener noreferrer"
                className="text-text-secondary hover:text-white transition-colors"
              >
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0024 12c0-6.63-5.37-12-12-12z"/></svg>
              </a>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: 'Active Signals', value: activeSignals.toString(), sub: 'Last 5 min', color: 'text-neon-green' },
            { label: 'Whale Alerts', value: whaleCount.toString(), sub: '>$1M tracked', color: 'text-neon-purple' },
            { label: 'Avg Confidence', value: `${avgConfidence}%`, sub: `${signals.length} signals`, color: 'text-neon-blue' },
            { label: 'Value Tracked', value: formatMoney(totalValueTracked), sub: 'Total volume', color: 'text-neon-orange' },
          ].map(stat => (
            <div key={stat.label} className="card animate-fade-in">
              <p className="stat-label">{stat.label}</p>
              <p className={classNames('stat-value mt-1', stat.color)}>{stat.value}</p>
              <p className="text-[11px] text-text-secondary mt-1">{stat.sub}</p>
            </div>
          ))}
        </div>

        {/* Signals Tab */}
        <div className={activeTab === 'signals' ? 'block' : 'hidden'}>
          <div className="card">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-sm font-semibold text-white">Live Signals</h2>
              <div className="flex items-center space-x-2">
                <input
                  type="text"
                  placeholder="Filter..."
                  value={search}
                  onChange={e => setSearch(e.target.value)}
                  className="bg-dark-800 border border-white/10 rounded-lg px-3 py-1.5 text-xs text-white placeholder-text-secondary focus:outline-none focus:border-neon-blue/50 w-40"
                />
                <span className="text-xs text-text-secondary">{filteredSignals.length} signals</span>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-white/5 text-xs text-text-secondary uppercase tracking-wider">
                    <th className="text-left py-2 pr-2 font-medium">Time</th>
                    <th className="text-left py-2 pr-2 font-medium">Type</th>
                    <th className="text-left py-2 pr-2 font-medium">Symbol</th>
                    <th className="text-left py-2 pr-2 font-medium">Side</th>
                    <th className="text-right py-2 pr-2 font-medium">Entry</th>
                    <th className="text-right py-2 pr-2 font-medium">Target</th>
                    <th className="text-right py-2 pr-2 font-medium">Stop</th>
                    <th className="text-center py-2 pr-2 font-medium">Conf</th>
                    <th className="text-right py-2 font-medium">Value</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredSignals.map((s, i) => (
                    <tr key={s.id} className="border-b border-white/5 hover:bg-white/[0.02] transition-colors animate-slide-up" style={{ animationDelay: `${i * 50}ms` }}>
                      <td className="py-2.5 pr-2">
                        <span className="text-xs text-text-secondary font-mono">{formatTime(s.created_at)}</span>
                      </td>
                      <td className="py-2.5 pr-2">
                        <span className={classNames(
                          'text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5 rounded',
                          s.type === 'whale' ? 'text-neon-purple bg-neon-purple/10' :
                          s.type === 'price_spike' ? 'text-neon-orange bg-neon-orange/10' :
                          'text-neon-blue bg-neon-blue/10'
                        )}>
                          {s.type.replace('_', ' ')}
                        </span>
                      </td>
                      <td className="py-2.5 pr-2">
                        <div className="flex items-center">
                          <ChainIcon chain={s.chain} />
                          <span className="font-semibold text-white">{s.symbol}</span>
                        </div>
                      </td>
                      <td className="py-2.5 pr-2">
                        <span className={classNames(
                          'text-[10px] font-bold uppercase px-1.5 py-0.5 rounded',
                          s.side === 'buy' ? 'text-neon-green bg-neon-green/10' : 'text-neon-red bg-neon-red/10'
                        )}>
                          {s.side}
                        </span>
                      </td>
                      <td className="py-2.5 pr-2 text-right font-mono text-xs">${s.entry_price.toFixed(s.entry_price < 10 ? 4 : 2)}</td>
                      <td className="py-2.5 pr-2 text-right font-mono text-xs text-neon-green">${s.target_price.toFixed(s.target_price < 10 ? 4 : 2)}</td>
                      <td className="py-2.5 pr-2 text-right font-mono text-xs text-neon-red">${s.stop_loss.toFixed(s.stop_loss < 10 ? 4 : 2)}</td>
                      <td className="py-2.5 pr-2 text-center">
                        <span className={classNames(
                          'text-xs font-mono font-semibold',
                          s.confidence >= 80 ? 'text-neon-green' : s.confidence >= 65 ? 'text-neon-orange' : 'text-text-secondary'
                        )}>
                          {s.confidence}%
                        </span>
                      </td>
                      <td className="py-2.5 text-right font-mono text-xs text-text-secondary">
                        {s.value_usd ? formatMoney(s.value_usd) : '-'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
          {/* Signal reason detail */}
          {filteredSignals.length > 0 && (
            <div className="mt-4 space-y-2">
              {filteredSignals.slice(0, 3).map(s => (
                <div key={`detail-${s.id}`} className="card bg-dark-600/30 animate-slide-up">
                  <div className="flex items-start space-x-2">
                    <ChainIcon chain={s.chain} />
                    <div className="min-w-0 flex-1">
                      <p className="text-sm text-white font-medium">{s.reason}</p>
                      <p className="text-xs text-text-secondary mt-0.5 font-mono">
                        {s.symbol} · {formatTime(s.created_at)} · Confidence {s.confidence}%
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Prices Tab */}
        <div className={activeTab === 'prices' ? 'block' : 'hidden'}>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {Object.entries(prices).map(([symbol, data]) => (
              <div key={symbol} className="card-hover animate-fade-in">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs text-text-secondary font-mono">{symbol}</span>
                  <span className={classNames(
                    'text-[10px] font-semibold px-1.5 py-0.5 rounded',
                    data.change >= 0 ? 'text-neon-green bg-neon-green/10' : 'text-neon-red bg-neon-red/10'
                  )}>
                    {data.change >= 0 ? '+' : ''}{data.change.toFixed(2)}%
                  </span>
                </div>
                <p className={classNames('stat-value', data.change >= 0 ? 'text-neon-green' : 'text-neon-red')}>
                  ${data.price.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </p>
                <div className="flex justify-between mt-2 text-[11px] text-text-secondary">
                  <span>H: ${data.high24.toLocaleString()}</span>
                  <span>L: ${data.low24.toLocaleString()}</span>
                </div>
                <div className="mt-2 h-1 bg-dark-600 rounded-full overflow-hidden">
                  <div
                    className={classNames('h-full rounded-full transition-all', data.change >= 0 ? 'bg-neon-green' : 'bg-neon-red')}
                    style={{ width: `${Math.min(100, ((data.price - data.low24) / (data.high24 - data.low24)) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Chains Tab */}
        <div className={activeTab === 'chains' ? 'block' : 'hidden'}>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Chain distribution */}
            <div className="card">
              <h2 className="text-sm font-semibold text-white mb-4">Chain Activity Distribution</h2>
              <div className="space-y-3">
                {Object.entries(chainData).sort((a, b) => b[1] - a[1]).map(([chain, count]) => {
                  const pct = signals.length ? (count / signals.length * 100).toFixed(0) : 0
                  return (
                    <div key={chain}>
                      <div className="flex items-center justify-between mb-1">
                        <div className="flex items-center">
                          <ChainIcon chain={chain} />
                          <span className="text-sm text-white capitalize font-medium">{chain}</span>
                        </div>
                        <span className="text-xs text-text-secondary font-mono">{count} signals ({pct}%)</span>
                      </div>
                      <div className="h-2 bg-dark-600 rounded-full overflow-hidden">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-neon-blue to-neon-purple"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Config info */}
            <div className="card">
              <h2 className="text-sm font-semibold text-white mb-4">Monitor Configuration</h2>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between items-center py-1 border-b border-white/5">
                  <span className="text-text-secondary">Chains</span>
                  <span className="text-white font-mono text-xs">5 active</span>
                </div>
                <div className="flex justify-between items-center py-1 border-b border-white/5">
                  <span className="text-text-secondary">CEX Feeds</span>
                  <span className="text-white font-mono text-xs">Binance (6 pairs)</span>
                </div>
                <div className="flex justify-between items-center py-1 border-b border-white/5">
                  <span className="text-text-secondary">Whale Threshold</span>
                  <span className="text-white font-mono text-xs">$100K</span>
                </div>
                <div className="flex justify-between items-center py-1 border-b border-white/5">
                  <span className="text-text-secondary">Price Spike</span>
                  <span className="text-white font-mono text-xs">≥0.5% / 30s</span>
                </div>
                <div className="flex justify-between items-center py-1">
                  <span className="text-text-secondary">Mode</span>
                  <span className={classNames('font-mono text-xs px-2 py-0.5 rounded', engineStatus === 'active' ? 'bg-neon-green/10 text-neon-green' : 'bg-neon-orange/10 text-neon-orange')}>
                    {engineStatus === 'active' ? 'Live' : 'Demo'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="text-center text-[10px] text-text-secondary py-6 border-t border-white/5">
          Mempool Trader v1 &middot; Multi-Chain Whale Monitoring System &middot;
          <span className="ml-1">
            {isLive ? 'Live — connected to engine' : 'Demo data'}
          </span>
        </div>
      </main>
    </div>
  )
}
