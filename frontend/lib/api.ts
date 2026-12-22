// O cookie da sessão só volta para a API se ela estiver no mesmo host da página.
function localApiUrl() {
  const host = typeof window !== 'undefined' && window.location.hostname === '127.0.0.1' ? '127.0.0.1' : 'localhost'
  return `http://${host}:8000`
}

const API_URL = process.env.NEXT_PUBLIC_API_URL || localApiUrl()

export class ApiError extends Error {}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      credentials: 'include',
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError('A API não respondeu. Confirme se ela está ligada e tente de novo.')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    throw new ApiError(typeof data?.detail === 'string' ? data.detail : 'Não deu certo. Tente de novo.')
  }
  return data as T
}

export type CaseStatus = 'open' | 'confirmed_scam' | 'false_alarm'

export type Case = {
  case_id: string
  is_test: boolean
  status: CaseStatus
  protected_person_alias: string
  guardian_alias: string
  message: string | null
  marks: [number, number][]
  score: number
  level: 'high' | 'medium' | 'low'
  signals: { id: string; label: string; weight: number }[]
  steps: string[]
  alert: { body: string; to_masked: string; status: 'sent' | 'simulated' | 'failed'; at: string } | null
  history: { text: string; at: string }[]
  created_at: string
}

export type CaseList = {
  summary: {
    total: number
    open: number
    high: number
    confirmed_scam: number
    false_alarm: number
    test: number
    by_signal: { label: string; cases: number }[]
  }
  cases: Case[]
}

export const getCases = () => call<CaseList>('GET', '/cases')
export const loadTestCases = () => call<CaseList>('POST', '/cases/test')
export const removeTestCases = () => call<CaseList>('DELETE', '/cases/test')
export const decideCase = (id: string, status: CaseStatus) => call<Case>('POST', `/cases/${id}/decision`, { status })

export type Consent = {
  status: 'pending' | 'active' | 'revoked'
  protected_person_alias: string
  guardian_alias: string
}

export const getConsent = () => call<Consent>('GET', '/consent')
export const acceptConsent = (protected_person_alias: string, guardian_alias: string) =>
  call<Consent>('POST', '/consent/accept', { protected_person_alias, guardian_alias })
export const revokeConsent = () => call<Consent>('POST', '/consent/revoke')

export type Settings = {
  protected_number: string
  trusted_contact: string
  dry_run: boolean
  beta_real_send_enabled: boolean
}

export const getSettings = () => call<Settings>('GET', '/settings')
export const updateSettings = (changes: Partial<Settings>) => call<Settings>('PUT', '/settings', changes)

export type Connection = {
  configured: boolean
  state: string
  qr_base64: string | null
}

export const getQr = () => call<Connection>('GET', '/whatsapp/qr')
export const reconnect = () => call<Connection>('POST', '/whatsapp/reconnect')

export type User = { email: string; full_name: string; mfa_enabled: boolean }
export type LoginResult = { mfa_required: boolean; mfa_setup_required: boolean; temporary_token: string | null }

export const getMe = () => call<{ user: User | null }>('GET', '/auth/me')
export const login = (email: string, password: string) => call<LoginResult>('POST', '/auth/login', { email, password })
export const register = (full_name: string, email: string, password: string) =>
  call<LoginResult>('POST', '/auth/register', { full_name, email, password })
export const logout = () => call('POST', '/auth/logout')
export const verifyMfa = (temporary_token: string, code: string) =>
  call<LoginResult>('POST', '/auth/mfa/verify', { temporary_token, code })
export const setupMfa = () => call<{ qr_code_base64: string; manual_secret: string }>('POST', '/auth/mfa/setup')
export const enableMfa = (code: string) => call<{ recovery_codes: string[] }>('POST', '/auth/mfa/enable', { code })
export const newRecoveryCodes = () =>
  call<{ recovery_codes: string[] }>('POST', '/auth/mfa/recovery-codes/regenerate')

export const getGoogleStatus = () => call<{ enabled: boolean }>('GET', '/auth/google/status')
export const googleLoginUrl = `${API_URL}/auth/google/login`
