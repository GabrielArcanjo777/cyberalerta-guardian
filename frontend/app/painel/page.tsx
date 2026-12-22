'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import Caso, { quando, SITUACAO } from '@/components/Caso'
import Tela from '@/components/Tela'
import { decideCase, getCases, getConsent, loadTestCases, removeTestCases, type CaseList, type CaseStatus } from '@/lib/api'
import { useAcao } from '@/lib/usar-acao'

const ATUALIZAR_A_CADA = 10_000

export default function PainelPage() {
  return <Tela>{() => <Painel />}</Tela>
}

function Painel() {
  const [lista, setLista] = useState<CaseList | null>(null)
  const [aberto, setAberto] = useState<string | null>(null)
  const [vendoCaso, setVendoCaso] = useState(false)
  const [autorizado, setAutorizado] = useState(true)
  const { ocupado, erro, rodar } = useAcao()

  // Fixa o primeiro caso: se chegar outro, o que está aberto não muda debaixo do clique.
  function mostrar(nova: CaseList) {
    setLista(nova)
    setAberto((atual) => atual ?? nova.cases[0]?.case_id ?? null)
  }

  useEffect(() => {
    void rodar(async () => {
      mostrar(await getCases())
      setAutorizado((await getConsent()).status === 'active')
    })
    const relogio = setInterval(() => getCases().then(mostrar, () => {}), ATUALIZAR_A_CADA)
    return () => clearInterval(relogio)
    // eslint-disable-next-line react-hooks/exhaustive-deps -- só ao abrir a tela
  }, [])

  if (!lista) {
    return erro ? <p className="aviso erro" role="alert">{erro}</p> : <p className="espera">Buscando os casos…</p>
  }

  const { summary: resumo, cases } = lista
  const caso = cases.find((item) => item.case_id === aberto) ?? cases[0]
  const maior = resumo.by_signal[0]?.cases ?? 1

  const decidir = (status: CaseStatus) => rodar(async () => {
    setAberto(caso.case_id)
    await decideCase(caso.case_id, status)
    setLista(await getCases())
  })
  const trocarTestes = (acao: () => Promise<CaseList>) => rodar(async () => {
    const nova = await acao()
    setLista(nova)
    setAberto(nova.cases[0]?.case_id ?? null)
    setVendoCaso(false)
  })

  return (
    <div className="painel" data-vendo-caso={vendoCaso}>
      <div className="cabeca">
        <h1>
          {resumo.total === 0 && 'Nenhum caso ainda.'}
          {resumo.total > 0 && resumo.open === 0 && 'Tudo revisado.'}
          {resumo.open > 0 && `${resumo.open} ${resumo.open === 1 ? 'caso espera' : 'casos esperam'} por você.`}
        </h1>
        <button
          type="button"
          className="texto"
          disabled={ocupado}
          onClick={() => trocarTestes(resumo.test ? removeTestCases : loadTestCases)}
        >
          {resumo.test ? 'Apagar casos de teste' : 'Carregar casos de teste'}
        </button>
      </div>

      {erro && <p className="aviso erro" role="alert">{erro}</p>}
      {!autorizado && (
        <p className="aviso">
          O WhatsApp ainda não está sendo lido: falta a autorização da pessoa. <Link href="/whatsapp">Autorizar e conectar</Link>
        </p>
      )}

      {resumo.total === 0 ? (
        <p className="vazio">
          Quando chegar uma mensagem com sinais de golpe, ela aparece aqui. Para conhecer o painel agora, carregue os
          casos de teste: são mensagens inventadas que passam pelas regras de verdade.
        </p>
      ) : (
        <div className="grade">
          <div className="lateral">
            <ul className="lista" aria-label="Casos">
              {cases.map((item) => (
                <li key={item.case_id}>
                  <button
                    type="button"
                    data-nivel={item.level}
                    aria-current={item === caso ? 'true' : undefined}
                    onClick={() => {
                      setAberto(item.case_id)
                      setVendoCaso(true)
                      window.scrollTo({ top: 0 })
                    }}
                  >
                    <b>{item.score}</b>
                    <span className="trecho">{item.message ?? 'Texto não guardado'}</span>
                    <span className="meta">
                      {item.protected_person_alias}, {quando(item.created_at)}
                      {item.status !== 'open' && <em>{SITUACAO[item.status]}</em>}
                    </span>
                  </button>
                </li>
              ))}
            </ul>

            <section className="resumo">
              <h2>O que mais aparece</h2>
              <ul>
                {resumo.by_signal.slice(0, 5).map((sinal) => (
                  <li key={sinal.label} style={{ '--parte': sinal.cases / maior } as React.CSSProperties}>
                    <span>{sinal.label}</span><b>{sinal.cases}</b>
                  </li>
                ))}
              </ul>
              <p>
                De {resumo.total} casos, {resumo.confirmed_scam} {resumo.confirmed_scam === 1 ? 'era' : 'eram'} golpe
                e {resumo.false_alarm} {resumo.false_alarm === 1 ? 'era' : 'eram'} alarme falso.
              </p>
            </section>
          </div>
          <Caso caso={caso} ocupado={ocupado} onDecidir={decidir} onVoltar={() => setVendoCaso(false)} />
        </div>
      )}
    </div>
  )
}
