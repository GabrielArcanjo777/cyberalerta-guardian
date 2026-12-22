import './globals.css'
import React from 'react'
import localFont from 'next/font/local'
import Header from '@/components/Header'
import GlobalAmbientBackground from '@/components/GlobalAmbientBackground'
import TauriDeepLinkBridge from '@/components/TauriDeepLinkBridge'

// Fonte de títulos desenhada para o projeto: scripts/fonte/gerar_pausa.py
const pausa = localFont({
  src: './fonts/pausa.woff2',
  weight: '700',
  variable: '--font-pausa',
  display: 'swap',
})

const antiFlashScript = `
(function(){
  try{
    var v=window.localStorage.getItem('cyberalerta-motion-preference')||window.localStorage.getItem('cyberalerta:a11y:reduced-motion');
    // Sem preferência salva: 'enabled' (mesmo padrão do usePrefersReducedMotion).
    // 'system' precisa ser mantido aqui; trocar por 'enabled' fazia a animação
    // rodar até a hidratação mesmo com o SO pedindo movimento reduzido.
    if(!v) v='enabled';
    document.documentElement.setAttribute('data-motion',v);
  }catch(e){}
})();
`

export const metadata = {
  title: 'CyberAlerta Guardian',
  description: 'Lê mensagens de um WhatsApp autorizado, aponta sinais de golpe e avisa um contato de confiança.'
}

export default function RootLayout({children}:{children:React.ReactNode}){
  return (
    <html lang="pt-BR" className={pausa.variable} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{__html: antiFlashScript}} />
      </head>
      <body>
        <div className="guardian-app-shell">
          <TauriDeepLinkBridge />
          <GlobalAmbientBackground />
          <a
            href="#conteudo-principal"
            className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[120] focus:rounded-md focus:bg-white focus:px-4 focus:py-3 focus:text-sm focus:font-bold focus:text-slate-950 focus:shadow-lg focus:outline focus:outline-2 focus:outline-offset-2 focus:outline-slate-950"
          >
            Pular para o conteúdo principal
          </a>
          <div className="guardian-content-shell mx-auto w-full max-w-[1760px] px-4 sm:px-6 lg:px-10 xl:px-14 overflow-x-hidden">
            <Header />
            <main id="conteudo-principal" className="relative z-10 mb-14 mt-8" tabIndex={-1}>{children}</main>
          </div>
        </div>
      </body>
    </html>
  )
}
