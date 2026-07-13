import './globals.css'

export const metadata = {
  title: 'Mempool Trader — Multi-Chain Whale Monitor',
  description: 'Real-time multi-chain mempool monitoring and whale alert system for crypto trading.',
  openGraph: {
    title: 'Mempool Trader — Multi-Chain Whale Monitor',
    description: 'Real-time whale alerts, price spikes, and DEX activity across Ethereum, Solana, BSC, Arbitrum & Base.',
  },
}

export default function RootLayout({ children }) {
  return (
    <html lang="en" className="dark">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet" />
      </head>
      <body className="antialiased min-h-screen">
        {children}
      </body>
    </html>
  )
}
