'use client'

import { useEffect, useState, type FormEvent } from 'react'
import Tela from '@/components/Tela'
import {
  acceptConsent, getConsent, getQr, getSettings, reconnect, revokeConsent, updateSettings,
  type Connection, type Consent, type Settings,
} from '@/lib/api'
import { useAcao } from '@/lib/usar-acao'

export default function WhatsAppPage() {
  return (
    <Tela>
      {() => (
        <div className="estreito">
          <h1>Ligar o WhatsApp</h1>
          <Autorizacao />
          <Envio />
          <Conexao />
        </div>
      )}
    </Tela>
  )
}

function Autorizacao() {
  const [consent, setConsent] = useState<Consent | null>(null)
  const { ocupado, erro, rodar } = useAcao()
  const ativo = consent?.status === 'active'

  useEffect(() => {
    void rodar(async () => setConsent(await getConsent()))
    // eslint-disable-next-line react-hooks/exhaustive-deps -- só ao abrir a tela
  }, [])

  function salvar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const campos = new FormData(evento.currentTarget)
    void rodar(async () => setConsent(await acceptConsent(String(campos.get('pessoa')).trim(), String(campos.get('contato')).trim())))
  }

  return (
    <section className="etapa" aria-labelledby="t1">
      <h2 id="t1">1. A pessoa autoriza</h2>
      <p>Sem a autorização dela, o Guardian descarta toda mensagem sem ler nem guardar.</p>
      {consent && (
        <form key={consent.status} onSubmit={salvar}>
          <p className="situacao" data-ligado={ativo} data-testid="autorizacao">
            {ativo ? `Autorizado por ${consent.protected_person_alias}.` : 'Ainda não autorizado.'}
          </p>
          <div className="campos">
            <label>Nome da pessoa<input name="pessoa" defaultValue={consent.protected_person_alias} maxLength={60} required /></label>
            <label>Nome do contato de confiança<input name="contato" defaultValue={consent.guardian_alias} maxLength={60} required /></label>
          </div>
          <div className="botoes">
            <button className="botao" disabled={ocupado}>{ativo ? 'Salvar nomes' : 'Autorizar'}</button>
            {ativo && (
              <button type="button" className="texto" disabled={ocupado} onClick={() => rodar(async () => setConsent(await revokeConsent()))}>
                Retirar autorização
              </button>
            )}
          </div>
        </form>
      )}
      {erro && <p className="aviso erro" role="alert">{erro}</p>}
    </section>
  )
}

function Envio() {
  const [settings, setSettings] = useState<Settings | null>(null)
  const [salvo, setSalvo] = useState(false)
  const [confirmando, setConfirmando] = useState(false)
  const { ocupado, erro, rodar } = useAcao()
  const real = Boolean(settings && !settings.dry_run && settings.beta_real_send_enabled)

  useEffect(() => {
    void rodar(async () => setSettings(await getSettings()))
    // eslint-disable-next-line react-hooks/exhaustive-deps -- só ao abrir a tela
  }, [])

  function salvar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const numero = String(new FormData(evento.currentTarget).get('numero')).replace(/[^\d+]/g, '')
    setSalvo(false)
    void rodar(async () => {
      setSettings(await updateSettings({ trusted_contact: numero }))
      setSalvo(true)
    })
  }

  const mudarEnvio = (ligar: boolean) => rodar(async () => {
    setConfirmando(false)
    setSettings(await updateSettings({ dry_run: !ligar, beta_real_send_enabled: ligar }))
  })

  return (
    <section className="etapa" aria-labelledby="t2">
      <h2 id="t2">2. Quem é avisado</h2>
      <p>É o único número para quem o Guardian pode escrever. Quem mandou a mensagem nunca recebe resposta.</p>
      {settings && (
        <>
          <form onSubmit={salvar}>
            <div className="campos">
              <label>WhatsApp do contato de confiança
                <input name="numero" type="tel" defaultValue={settings.trusted_contact} placeholder="+55 21 99999 0000" onChange={() => setSalvo(false)} />
              </label>
            </div>
            <div className="botoes">
              <button className="botao" disabled={ocupado}>Salvar número</button>
              {salvo && <p role="status">Número salvo.</p>}
            </div>
          </form>
          <p className="situacao" data-ligado={real} data-testid="envio">
            {real ? 'Envio de verdade ligado.' : 'Envio simulado: o aviso aparece no painel, mas nada sai daqui.'}
          </p>
          {real && <button type="button" className="texto" disabled={ocupado} onClick={() => mudarEnvio(false)}>Voltar para simulado</button>}
          {!real && !confirmando && (
            <button type="button" className="texto" disabled={ocupado || !settings.trusted_contact} onClick={() => setConfirmando(true)}>
              Ligar envio de verdade
            </button>
          )}
          {confirmando && (
            <div className="aviso">
              <p>A partir de agora, cada golpe com 65 pontos ou mais manda uma mensagem real para {settings.trusted_contact}.</p>
              <div className="botoes">
                <button type="button" className="botao" disabled={ocupado} onClick={() => mudarEnvio(true)}>Ligar envio real</button>
                <button type="button" className="texto" onClick={() => setConfirmando(false)}>Cancelar</button>
              </div>
            </div>
          )}
        </>
      )}
      {erro && <p className="aviso erro" role="alert">{erro}</p>}
    </section>
  )
}

const ESTADO: Record<string, string> = {
  not_configured: 'Falta configurar a Evolution API.',
  unreachable: 'A Evolution API não respondeu.',
  close: 'Desconectado.',
  connecting: 'Esperando você ler o QR code.',
  open: 'WhatsApp conectado.',
}

function Conexao() {
  const [conexao, setConexao] = useState<Connection | null>(null)
  const { ocupado, erro, rodar } = useAcao()
  const conectado = conexao?.state === 'open'
  const configurado = conexao?.configured

  useEffect(() => {
    void rodar(async () => setConexao(await getQr()))
    // eslint-disable-next-line react-hooks/exhaustive-deps -- só ao abrir a tela
  }, [])

  // O QR code vence rápido: busca outro até conectar.
  useEffect(() => {
    if (!configurado || conectado) return
    const relogio = setInterval(() => getQr().then(setConexao, () => {}), 5_000)
    return () => clearInterval(relogio)
  }, [configurado, conectado])

  return (
    <section className="etapa" aria-labelledby="t3">
      <h2 id="t3">3. Conectar o aparelho</h2>
      <p>Usa a Evolution API, que não é oficial. O WhatsApp pode bloquear o número, então prefira um que você possa perder.</p>
      {conexao && (
        <>
          <p className="situacao" data-ligado={conectado}>{ESTADO[conexao.state] ?? 'Situação desconhecida.'}</p>
          {!conexao.configured && (
            <p>O passo a passo está em <a href="https://github.com/GabrielArcanjo777/cyberalerta-guardian/blob/main/docs/instalar.md#ligar-o-whatsapp">docs/instalar.md</a>. O app Android não precisa disto.</p>
          )}
          {conexao.qr_base64 && !conectado && (
            <figure className="qr">
              {/* eslint-disable-next-line @next/next/no-img-element -- imagem gerada na hora */}
              <img src={conexao.qr_base64} alt="QR code para conectar o WhatsApp" width={240} height={240} />
              <figcaption>No WhatsApp, abra Aparelhos conectados, toque em Conectar aparelho e aponte a câmera.</figcaption>
            </figure>
          )}
          {conexao.configured && !conectado && (
            <button type="button" className="texto" disabled={ocupado} onClick={() => rodar(async () => setConexao(await reconnect()))}>Reconectar</button>
          )}
        </>
      )}
      {erro && <p className="aviso erro" role="alert">{erro}</p>}
    </section>
  )
}
