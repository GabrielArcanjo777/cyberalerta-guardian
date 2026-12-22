import Mensagem from '@/components/Mensagem'
import type { Case, CaseStatus } from '@/lib/api'

export const RISCO = { high: 'Tem cara de golpe', medium: 'Desconfie', low: 'Sem sinal forte' }
export const SITUACAO: Record<CaseStatus, string> = {
  open: 'Aberto',
  confirmed_scam: 'Era golpe',
  false_alarm: 'Alarme falso',
}
const AVISO = {
  sent: 'Enviado',
  simulated: 'Simulado, nada saiu daqui',
  failed: 'Falhou, avise você mesmo',
}

const MOTIVO: Record<string, string> = {
  sender_is_contact: 'A mensagem veio do número do contato de confiança. O aviso não saiu para não responder a um golpista. Ligue para ele.',
  too_many: 'Não enviado: já saíram 5 avisos nos últimos 10 minutos.',
  interrupted: 'O envio começou e não houve confirmação. Avise você mesmo.',
}

export const quando = (data: string) =>
  new Date(data).toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })

type Props = { caso: Case; ocupado: boolean; onDecidir: (status: CaseStatus) => void; onVoltar: () => void }

export default function Caso({ caso, ocupado, onDecidir, onVoltar }: Props) {
  return (
    <article className="caso" data-nivel={caso.level} aria-labelledby="titulo-caso">
      <button type="button" className="texto voltar" onClick={onVoltar}>Voltar para a lista</button>
      <p className="para">
        Mensagem para <b>{caso.protected_person_alias}</b>, {quando(caso.created_at)}
        {caso.is_test && <span className="selo">caso de teste</span>}
      </p>
      <Mensagem caso={caso} />

      <div className="placar">
        <h2 id="titulo-caso">{RISCO[caso.level]}</h2>
        <p><b>{caso.score}</b> de 100</p>
      </div>
      <div className="regua" style={{ '--pontos': caso.score } as React.CSSProperties} aria-hidden="true"><i /></div>

      <div className="decisao">
        {caso.status === 'open' ? (
          <>
            <button type="button" className="botao" disabled={ocupado} onClick={() => onDecidir('confirmed_scam')}>Era golpe</button>
            <button type="button" className="botao claro" disabled={ocupado} onClick={() => onDecidir('false_alarm')}>Alarme falso</button>
          </>
        ) : (
          <>
            <p>Você marcou: <b>{SITUACAO[caso.status].toLowerCase()}</b>.</p>
            <button type="button" className="texto" disabled={ocupado} onClick={() => onDecidir('open')}>Reabrir</button>
          </>
        )}
      </div>

      <div className="colunas">
        <section>
          <h3>Por que</h3>
          <ul className="sinais">
            {caso.signals.map((sinal) => <li key={sinal.id}><b>+{sinal.weight}</b>{sinal.label}</li>)}
          </ul>
        </section>
        <section>
          <h3>O que fazer</h3>
          <ul>{caso.steps.map((passo) => <li key={passo}>{passo}</li>)}</ul>
        </section>
        <section>
          <h3>Aviso para {caso.guardian_alias}</h3>
          {caso.alert ? (
            <>
              <p className="situacao-aviso">{MOTIVO[caso.alert.reason ?? ''] ?? AVISO[caso.alert.status]}</p>
              <p className="texto-aviso">{caso.alert.body}</p>
            </>
          ) : (
            <p>Não foi avisado. O aviso só sai a partir de 65 pontos.</p>
          )}
        </section>
        <section>
          <h3>Histórico</h3>
          <ul>{caso.history.map((item) => <li key={item.at + item.text}><time>{quando(item.at)}</time> {item.text}</li>)}</ul>
        </section>
      </div>
    </article>
  )
}
