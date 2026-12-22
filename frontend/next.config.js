// Telas antigas que viraram uma só.
const NO_PAINEL = [
  'admin', 'assisted-demo', 'before-pix', 'chatbot-demo', 'dashboard', 'family-console', 'global',
  'help-network', 'intake', 'integrations', 'ml-lab', 'pilot', 'recovery', 'simulator', 'trust-center',
]

/** @type {import('next').NextConfig} */
module.exports = {
  reactStrictMode: true,
  devIndicators: false,
  // Sem isto o Next 16 bloqueia /_next/* quando o painel é aberto em 127.0.0.1.
  allowedDevOrigins: ['127.0.0.1'],
  redirects: async () => [
    { source: '/', destination: '/painel', permanent: false },
    { source: '/whatsapp-setup', destination: '/whatsapp', permanent: true },
    ...NO_PAINEL.map((tela) => ({ source: `/${tela}`, destination: '/painel', permanent: true })),
  ],
}
