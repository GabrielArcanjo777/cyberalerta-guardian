'use client'

import { useRouter } from 'next/navigation'
import { useEffect, useState, type FormEvent } from 'react'
import Marca from '@/components/Marca'
import { getGoogleStatus, getMe, googleLoginUrl, login, register, verifyMfa, type LoginResult } from '@/lib/api'
import { destinoSeguro } from '@/lib/destino'
import { useAcao } from '@/lib/usar-acao'

const FALHA_GOOGLE: Record<string, string> = {
  state: 'A tentativa expirou. Entre com o Google de novo.',
  user: 'Esta conta do Google não está liberada aqui.',
}

export default function LoginPage() {
  const router = useRouter()
  const [criando, setCriando] = useState(false)
  const [token, setToken] = useState<string | null>(null)
  const [google, setGoogle] = useState(false)
  const { ocupado, erro, setErro, rodar } = useAcao()

  const destino = () => destinoSeguro(new URLSearchParams(window.location.search).get('depois'))

  useEffect(() => {
    const busca = new URLSearchParams(window.location.search)
    if (busca.has('google')) {
      setErro(FALHA_GOOGLE[busca.get('reason') ?? ''] ?? 'O login com o Google não deu certo. Entre com e-mail e senha.')
    }
    getMe().then(({ user }) => user && router.replace(destino()), () => {})
    getGoogleStatus().then(({ enabled }) => setGoogle(enabled), () => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps -- só ao abrir a tela
  }, [])

  function continuar(resultado: LoginResult) {
    if (resultado.mfa_required) setToken(resultado.temporary_token)
    else router.push(resultado.mfa_setup_required ? '/mfa' : destino())
  }

  function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const campos = new FormData(evento.currentTarget)
    const valor = (nome: string) => String(campos.get(nome) ?? '')
    void rodar(async () => {
      if (token) return continuar(await verifyMfa(token, valor('codigo').trim()))
      if (!criando) return continuar(await login(valor('email'), valor('senha')))
      if (valor('senha') !== valor('repetir')) throw new Error('As senhas não são iguais.')
      return continuar(await register(valor('nome'), valor('email'), valor('senha')))
    })
  }

  const titulo = token ? 'Digite o código.' : criando ? 'Crie sua conta.' : 'Entre no painel.'

  return (
    <div className="entrada">
      <Marca />
      <main>
        <h1>{titulo}</h1>
        <form onSubmit={enviar} key={token ? 'codigo' : criando ? 'criar' : 'entrar'}>
          {token && (
            <label>Código do autenticador ou de recuperação
              <input name="codigo" autoComplete="one-time-code" minLength={6} maxLength={12} required autoFocus />
            </label>
          )}
          {!token && (
            <>
              {criando && <label>Nome<input name="nome" autoComplete="name" minLength={2} required /></label>}
              <label>E-mail<input name="email" type="email" autoComplete="email" required /></label>
              <label>Senha
                <input name="senha" type="password" autoComplete={criando ? 'new-password' : 'current-password'} aria-describedby={criando ? 'regra' : undefined} required />
              </label>
              {criando && (
                <>
                  <p id="regra">Pelo menos 12 caracteres, com maiúscula, minúscula, número e símbolo.</p>
                  <label>Repita a senha<input name="repetir" type="password" autoComplete="new-password" required /></label>
                </>
              )}
            </>
          )}
          {erro && <p className="aviso erro" role="alert">{erro}</p>}
          <button className="botao" disabled={ocupado}>{token ? 'Confirmar' : criando ? 'Criar conta' : 'Entrar'}</button>
          {google && !token && <a className="botao claro" href={googleLoginUrl}>Entrar com o Google</a>}
        </form>
        <button
          type="button"
          className="texto"
          onClick={() => {
            setErro('')
            if (token) setToken(null)
            else setCriando(!criando)
          }}
        >
          {token || criando ? 'Voltar para o login' : 'Ainda não tenho conta'}
        </button>
      </main>
    </div>
  )
}
