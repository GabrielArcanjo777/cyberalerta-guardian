"use client"

import Link from 'next/link'
import {useRouter} from 'next/navigation'
import React, {FormEvent, useEffect, useState} from 'react'
import Button from '@/components/Button'
import {
  getAuthMe,
  getGoogleAuthStatus,
  getGoogleLoginUrl,
  postLogin,
  postMfaVerify,
  postRegister,
} from '@/lib/api'
import {LoginResponse} from '@/lib/types'
import {sanitizeAuthRedirect, DEFAULT_REDIRECT} from '@/lib/sanitize'

type AuthMode = 'login' | 'register'

function nextRouteFor(result: LoginResponse, redirect?: string | null){
  if(result.mfa_setup_required) return '/mfa'
  const safe = sanitizeAuthRedirect(redirect)
  if(safe) return safe
  return DEFAULT_REDIRECT
}

function authErrorMessage(error: unknown, fallback: string){
  if(error instanceof Error && error.message) return error.message
  return fallback
}

const googleFailureMessages: Record<string, string> = {
  config: 'Google OAuth não está configurado corretamente no backend.',
  state: 'Sessão expirada. Tente novamente.',
  token: 'Falha ao validar resposta do Google.',
  user: 'Conta Google não autorizada para este ambiente.',
  unknown: 'Não foi possível concluir o login com Google. Tente novamente.',
}

export default function LoginPage(){
  const router = useRouter()
  const [mode,setMode] = useState<AuthMode>('login')
  const [email,setEmail] = useState('')
  const [fullName,setFullName] = useState('')
  const [password,setPassword] = useState('')
  const [passwordConfirm,setPasswordConfirm] = useState('')
  const [mfaCode,setMfaCode] = useState('')
  const [pendingMfa,setPendingMfa] = useState<LoginResponse | null>(null)
  const [loading,setLoading] = useState(false)
  const [error,setError] = useState<string | null>(null)
  const [notice,setNotice] = useState<string | null>(null)

  const [googleEnabled,setGoogleEnabled] = useState(false)

  useEffect(()=>{
    let active = true
    getGoogleAuthStatus()
      .then(status=>{ if(active) setGoogleEnabled(status.enabled) })
      .catch(()=>{})
    return ()=>{ active = false }
  },[])

  const redirect = typeof window !== 'undefined'
    ? new URLSearchParams(window.location.search).get('redirect')
    : null

  useEffect(()=>{
    const query = new URLSearchParams(window.location.search)
    const google = query.get('google')
    const reason = query.get('reason')
    const auth = query.get('auth')
    if(auth === 'google'){
      setNotice('Login com Google concluído.')
    }
    if(google === 'disabled'){
      setError('Google OAuth está desabilitado no backend. Use login local ou configure as variáveis GOOGLE_* no .env.')
    }
    if(google === 'not_configured'){
      setError('Google OAuth ainda precisa do GOOGLE_CLIENT_SECRET no .env.')
    }
    if(google === 'failed'){
      setError(
        reason && googleFailureMessages[reason]
          ? googleFailureMessages[reason]
          : 'Não foi possível concluir o login com Google. Verifique credenciais, redirect URI e domínio permitido.'
      )
    }
    if(google === 'mfa_required'){
      setError('Esta conta Google exige MFA local. Entre com email e senha para concluir a verificação.')
    }
  },[])

  // If a session is already active, don't show the login form again — send the
  // user straight to their console. This makes the header's "Acessar console"
  // link land on the app instead of looking like it logged them out.
  useEffect(()=>{
    let active = true
    getAuthMe()
      .then((session)=>{
        if(!active || !session.user) return
        const dest = sanitizeAuthRedirect(redirect) || DEFAULT_REDIRECT
        router.replace(dest)
      })
      .catch(()=>{})
    return ()=>{ active = false }
  },[router, redirect])

  async function onSubmit(event:FormEvent<HTMLFormElement>){
    event.preventDefault()
    setLoading(true)
    setError(null)
    setNotice(null)
    try{
      const result = await postLogin({email, password})
      if(result.mfa_required){
        setPendingMfa(result)
        return
      }
      router.push(nextRouteFor(result, redirect))
    }catch(error){
      setError(authErrorMessage(error, 'E-mail ou senha não conferem.'))
    }finally{
      setLoading(false)
    }
  }

  async function onRegisterSubmit(event:FormEvent<HTMLFormElement>){
    event.preventDefault()
    setLoading(true)
    setError(null)
    setNotice(null)
    try{
      if(password !== passwordConfirm){
        throw new Error('As senhas não são iguais.')
      }
      const result = await postRegister({email, full_name: fullName, password})
      router.push(nextRouteFor(result, redirect))
    }catch(error){
      setError(authErrorMessage(error, 'Não foi possível criar a conta.'))
    }finally{
      setLoading(false)
    }
  }

  async function onMfaSubmit(event:FormEvent<HTMLFormElement>){
    event.preventDefault()
    if(!pendingMfa?.temporary_token) return
    setLoading(true)
    setError(null)
    setNotice(null)
    try{
      const result = await postMfaVerify(pendingMfa.temporary_token, mfaCode)
      router.push(nextRouteFor(result, redirect))
    }catch(error){
      setError(authErrorMessage(error, 'Código inválido. Digite o que aparece agora no aplicativo.'))
    }finally{
      setLoading(false)
    }
  }

  function startGoogleLogin(){
    window.location.assign(getGoogleLoginUrl())
  }

  return (
    <div className="guardian-auth-page">
      <div className="guardian-auth-glow guardian-auth-glow-a" aria-hidden="true" />
      <div className="guardian-auth-glow guardian-auth-glow-b" aria-hidden="true" />

      <section className="guardian-auth-shell">
        <div className="guardian-auth-left">
          <div className="guardian-auth-brand">
            <span className="guardian-auth-brand-mark">
              <span className="guardian-auth-brand-dot" />
            </span>
            <span className="guardian-auth-brand-name">CyberAlerta Guardian</span>
          </div>

          <div className="guardian-auth-left-content">
            <h1 className="guardian-auth-title">
              Entre no painel do Guardian.
            </h1>
            <p className="guardian-auth-subtitle">
              A conta fica só no seu computador. Use para autorizar a análise e rever os casos.
            </p>
          </div>
        </div>

        <div className="guardian-auth-right">
          <div className="guardian-auth-panel">
            <div className="guardian-auth-tabs">
              <button
                type="button"
                onClick={()=>{
                  setMode('login')
                  setPendingMfa(null)
                  setError(null)
                }}
                className={`guardian-auth-tab ${mode === 'login' && !pendingMfa ? 'is-active' : ''}`}
              >
                Entrar
              </button>
              <button
                type="button"
                onClick={()=>{
                  setMode('register')
                  setPendingMfa(null)
                  setError(null)
                }}
                className={`guardian-auth-tab ${mode === 'register' && !pendingMfa ? 'is-active' : ''}`}
              >
                Criar conta
              </button>
            </div>

            {notice && <div className="guardian-auth-notice guardian-auth-notice-ok">{notice}</div>}
            {error && <div role="alert" className="guardian-auth-notice guardian-auth-notice-error">{error}</div>}

            {!pendingMfa && mode === 'login' && (
              <form className="guardian-auth-form" onSubmit={onSubmit}>
                <label className="guardian-auth-label">
                  E-mail
                  <input
                    type="email"
                    value={email}
                    onChange={event=>setEmail(event.target.value)}
                    className="guardian-auth-input"
                    autoComplete="email"
                    required
                  />
                </label>
                <label className="guardian-auth-label">
                  Senha
                  <input
                    type="password"
                    value={password}
                    onChange={event=>setPassword(event.target.value)}
                    className="guardian-auth-input"
                    autoComplete="current-password"
                    required
                  />
                </label>

                <Button type="submit" className="guardian-auth-button-primary" disabled={loading}>
                  {loading ? 'Entrando...' : 'Entrar'}
                </Button>

                {googleEnabled && (
                  <button
                    type="button"
                    onClick={startGoogleLogin}
                    className="guardian-auth-button-google"
                  >
                    Entrar com Google
                  </button>
                )}
              </form>
            )}

            {!pendingMfa && mode === 'register' && (
              <form className="guardian-auth-form" onSubmit={onRegisterSubmit}>
                <label className="guardian-auth-label">
                  Nome
                  <input
                    type="text"
                    value={fullName}
                    onChange={event=>setFullName(event.target.value)}
                    className="guardian-auth-input"
                    autoComplete="name"
                    required
                  />
                </label>
                <label className="guardian-auth-label">
                  E-mail
                  <input
                    type="email"
                    value={email}
                    onChange={event=>setEmail(event.target.value)}
                    className="guardian-auth-input"
                    autoComplete="email"
                    required
                  />
                </label>
                <label className="guardian-auth-label">
                  Senha
                  <input
                    type="password"
                    value={password}
                    onChange={event=>setPassword(event.target.value)}
                    className="guardian-auth-input"
                    autoComplete="new-password"
                    aria-describedby="password-rule"
                    required
                  />
                </label>
                <p id="password-rule" className="guardian-auth-hint">
                  Pelo menos 12 caracteres, com maiúscula, minúscula, número e símbolo.
                </p>
                <label className="guardian-auth-label">
                  Confirmar senha
                  <input
                    type="password"
                    value={passwordConfirm}
                    onChange={event=>setPasswordConfirm(event.target.value)}
                    className="guardian-auth-input"
                    autoComplete="new-password"
                    required
                  />
                </label>

                <Button type="submit" className="guardian-auth-button-primary" disabled={loading}>
                  {loading ? 'Criando conta...' : 'Criar conta'}
                </Button>
                <p className="guardian-auth-hint">
                  Esta conta autoriza a análise e revê casos. Administrador é criado com python iniciar.py --admin.
                </p>
              </form>
            )}

            {pendingMfa && (
              <form className="guardian-auth-form" onSubmit={onMfaSubmit}>
                <div className="guardian-auth-mfa-header">
                  <p className="guardian-auth-mfa-title">Código do autenticador</p>
                  <p className="guardian-auth-mfa-subtitle">Digite os 6 dígitos que aparecem no aplicativo.</p>
                </div>
                <input
                  inputMode="numeric"
                  pattern="[0-9]*"
                  maxLength={6}
                  value={mfaCode}
                  onChange={event=>setMfaCode(event.target.value)}
                  className="guardian-auth-input guardian-auth-input-mfa"
                  autoComplete="one-time-code"
                  required
                />
                <Button type="submit" className="guardian-auth-button-primary" disabled={loading}>
                  {loading ? 'Verificando...' : 'Verificar'}
                </Button>
                <button type="button" className="guardian-auth-back" onClick={()=>setPendingMfa(null)}>
                  Voltar para login
                </button>
              </form>
            )}

            <div className="guardian-auth-panel-link">
              Quer pedir um código no login? <Link href="/mfa" className="guardian-auth-link">Configurar autenticador</Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
