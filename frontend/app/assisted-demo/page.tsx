"use client"

import {useState} from 'react'
import Link from 'next/link'
import {heroScenariosFor} from '@/lib/heroScenarios'
import styles from './demo.module.css'

const signalLabels:Record<string, string> = {
  urgency: 'Urgência',
  pix_or_payment: 'Pix ou pagamento',
  new_number: 'Número novo',
  password_or_code: 'Pedido de código',
  fake_bank: 'Falso banco',
  unknown_link: 'Link suspeito',
  prize_lure: 'Promessa de prêmio',
}

const scenarios = heroScenariosFor('pt-BR')

export default function AssistedDemoPage(){
  const [selectedId, setSelectedId] = useState(scenarios[0].id)
  const scenario = scenarios.find(item=>item.id === selectedId) ?? scenarios[0]
  const high = scenario.risk === 'high'

  return (
    <div className={styles.page}>
      <h1>Escolha uma mensagem e veja a conta</h1>
      <p className={styles.lead}>
        Mensagens de exemplo. Os sinais, os pesos e o resultado são os do motor de regras do projeto. Nada é enviado.
      </p>

      <div className={styles.layout}>
        <fieldset className={styles.choices}>
          <legend>Mensagem recebida</legend>
          {scenarios.map(item=> (
            <label key={item.id}>
              <input
                type="radio"
                name="scenario"
                value={item.id}
                checked={item.id === scenario.id}
                onChange={()=>setSelectedId(item.id)}
              />
              <span>{item.message}</span>
            </label>
          ))}
        </fieldset>

        <div className={styles.result} aria-live="polite" data-testid="demo-result">
          <h2>Sinais encontrados</h2>
          <ul className={styles.signals}>
            {scenario.signals.map(signal=> (
              <li key={signal.id}>
                <span>{signalLabels[signal.id] ?? signal.id}</span>
                <span>+{signal.weight}</span>
              </li>
            ))}
          </ul>
          <p className={styles.total} data-risk={scenario.risk}>
            <span>{high ? 'Risco alto' : 'Risco médio'}</span>
            <strong>{scenario.score}</strong>
          </p>

          <h2>O que acontece</h2>
          {scenario.alerted ? (
            <>
              <p>A soma chegou a 65, então o contato de confiança recebe um aviso como este:</p>
              <blockquote>
                Alerta Guardian: Dona Lúcia recebeu uma mensagem com sinais de golpe. Risco: alto. Sinais:{' '}
                {scenario.signals.map(signal=>signalLabels[signal.id] ?? signal.id).join(', ')}. Acesse o caso para revisar.
              </blockquote>
            </>
          ) : (
            <p>A soma ficou entre 40 e 64. Vira um caso no console para alguém revisar, e ninguém é avisado.</p>
          )}
          <p>Quem mandou a mensagem não recebe resposta.</p>
        </div>
      </div>

      <div className={styles.actions}>
        <Link href="/before-pix">Analisar outra mensagem</Link>
        <Link href="/whatsapp-setup">Conectar WhatsApp</Link>
      </div>
    </div>
  )
}
