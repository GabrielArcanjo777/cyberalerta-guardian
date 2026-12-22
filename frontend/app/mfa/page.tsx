'use client'

import { useState, type FormEvent } from 'react'
import Tela from '@/components/Tela'
import { enableMfa, newRecoveryCodes, setupMfa, type User } from '@/lib/api'
import { useAcao } from '@/lib/usar-acao'

export default function SegurancaPage() {
  return <Tela>{(user) => <Seguranca user={user} />}</Tela>
}

function Seguranca({ user }: { user: User }) {
  const [ligado, setLigado] = useState(user.mfa_enabled)
  const [chave, setChave] = useState<{ qr_code_base64: string; manual_secret: string } | null>(null)
  const [codigos, setCodigos] = useState<string[] | null>(null)
  const { ocupado, erro, rodar } = useAcao()

  function confirmar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const codigo = String(new FormData(evento.currentTarget).get('codigo'))
    void rodar(async () => {
      setCodigos((await enableMfa(codigo)).recovery_codes)
      setLigado(true)
      setChave(null)
    })
  }

  return (
    <div className="estreito">
      <h1>Segurança</h1>
      <section className="etapa">
        <h2>Código no login</h2>
        <p>Além da senha, o painel pede um código de um aplicativo autenticador no seu celular.</p>
        <p className="situacao" data-ligado={ligado}>{ligado ? 'Ligado.' : 'Desligado.'}</p>

        {!ligado && !chave && <button type="button" className="botao" disabled={ocupado} onClick={() => rodar(async () => setChave(await setupMfa()))}>Ligar</button>}
        {ligado && !codigos && (
          <button type="button" className="texto" disabled={ocupado} onClick={() => rodar(async () => setCodigos((await newRecoveryCodes()).recovery_codes))}>
            Gerar novos códigos de recuperação
          </button>
        )}

        {chave && (
          <form onSubmit={confirmar}>
            <figure className="qr">
              {/* eslint-disable-next-line @next/next/no-img-element -- imagem gerada na hora */}
              <img src={`data:image/svg+xml;base64,${chave.qr_code_base64}`} alt="QR code do autenticador" width={200} height={200} />
              <figcaption>Leia com o autenticador ou digite a chave <code>{chave.manual_secret}</code></figcaption>
            </figure>
            <div className="campos">
              <label>Código de 6 dígitos<input name="codigo" inputMode="numeric" autoComplete="one-time-code" minLength={6} maxLength={6} required /></label>
            </div>
            <div className="botoes"><button className="botao" disabled={ocupado}>Confirmar</button></div>
          </form>
        )}

        {codigos && (
          <div className="aviso">
            <p>Guarde estes códigos. Cada um vale uma vez, se você perder o celular. Eles não aparecem de novo.</p>
            <ul className="codigos">{codigos.map((codigo) => <li key={codigo}><code>{codigo}</code></li>)}</ul>
          </div>
        )}
        {erro && <p className="aviso erro" role="alert">{erro}</p>}
      </section>
    </div>
  )
}
