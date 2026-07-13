/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: 'standalone',
  env: {
    ENGINE_API_URL: process.env.ENGINE_API_URL || '',
  },
}

module.exports = nextConfig
