'use client'

import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { useEffect, useState, type ReactNode } from 'react'
import Marca from '@/components/Marca'
import { getMe, logout, type User } from '@/lib/api'

const MENU = [
  { href: '/painel', nome: 'Casos' },
  { href: '/whatsapp', nome: 'WhatsApp' },
  { href: '/mfa', nome: 'Segurança' },
]

/** Topo e porteiro: sem conta aberta, manda para o login. */
export default function Tela({ children }: { children: (user: User) => ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [erro, setErro] = useState('')
  const caminho = usePathname()
  const router = useRouter()

  useEffect(() => {
    getMe().then(
      (sessao) => (sessao.user ? setUser(sessao.user) : router.replace(`/login?depois=${caminho}`)),
      (falha: Error) => setErro(falha.message),
    )
  }, [caminho, router])

  async function sair() {
    await logout().catch(() => {})
    router.replace('/login')
  }

  return (
    <>
      <a className="pular" href="#conteudo">Pular para o conteúdo</a>
      <header className="topo">
        <div className="largura">
          <Marca />
          {user && (
            <nav aria-label="Principal">
              {MENU.map(({ href, nome }) => (
                <Link key={href} href={href} aria-current={caminho === href ? 'page' : undefined}>{nome}</Link>
              ))}
              <button type="button" onClick={sair}>Sair</button>
            </nav>
          )}
        </div>
      </header>
      <main id="conteudo" className="largura" tabIndex={-1}>
        {erro && <p className="aviso erro" role="alert">{erro}</p>}
        {!erro && !user && <p className="espera">Abrindo sua conta…</p>}
        {user && children(user)}
      </main>
    </>
  )
}
