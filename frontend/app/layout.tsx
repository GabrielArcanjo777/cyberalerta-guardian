import './estilo.css'
import type { Metadata, Viewport } from 'next'
import localFont from 'next/font/local'
import type { ReactNode } from 'react'

// Fonte de títulos desenhada para o projeto: scripts/fonte/gerar_pausa.py
const pausa = localFont({ src: './fonts/pausa.woff2', weight: '700', variable: '--pausa' })
// Onest, de Simpals, licença SIL OFL 1.1
const onest = localFont({ src: './fonts/onest.woff2', weight: '100 900', variable: '--onest' })

export const metadata: Metadata = {
  title: 'Guardian, painel',
  description: 'Casos de golpe encontrados no WhatsApp autorizado e avisos ao contato de confiança.',
}

export const viewport: Viewport = { themeColor: '#0b4a43' }

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="pt-BR" className={`${pausa.variable} ${onest.variable}`}>
      <body>{children}</body>
    </html>
  )
}
