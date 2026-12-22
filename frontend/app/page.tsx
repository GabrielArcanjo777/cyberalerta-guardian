"use client"

import Link from 'next/link'
import HeroSection from '@/components/HeroSection'
import {heroScenariosFor} from '@/lib/heroScenarios'
import {type Locale, useGuardianLocale} from '@/lib/i18n'
import styles from './home.module.css'

type HomeCopy = {
  examplesTitle:string
  examplesNote:string
  risk:Record<string, string>
  alerted:string
  reviewed:string
  stepsTitle:string
  steps:Array<{title:string; detail:string}>
  limitsTitle:string
  limits:string[]
  tryTitle:string
  tryAction:string
  repoAction:string
}

const homeCopy:Record<Locale, HomeCopy> = {
  'pt-BR': {
    examplesTitle: 'O que acontece com cada mensagem',
    examplesNote: 'São exemplos, mas o risco e o destino são os que o motor de regras devolve para estes textos.',
    risk: {high: 'Risco alto', medium: 'Risco médio'},
    alerted: 'Contato de confiança avisado',
    reviewed: 'Vira caso para revisão, sem alerta',
    stepsTitle: 'Como funciona',
    steps: [
      {title: 'A pessoa autoriza', detail: 'Sem consentimento ativo, a mensagem é descartada antes da análise.'},
      {title: 'As regras leem a mensagem', detail: 'Cada sinal encontrado tem nome e peso. A soma é o risco.'},
      {title: 'O caso aparece no console', detail: 'De 40 pontos para cima, com os sinais que pesaram.'},
      {title: 'O contato de confiança é avisado', detail: 'Só no risco alto, a partir de 65 pontos. Quem mandou a mensagem nunca recebe resposta.'},
    ],
    limitsTitle: 'O que ainda não funciona',
    limits: [
      'A maioria dos golpes não gera alerta. No conjunto de teste, que é sintético, foram 20 de 150, sem alarme falso.',
      'O WhatsApp usa a Evolution API, que não é oficial. O número pode ser bloqueado.',
      'É um projeto de estudo que roda no seu computador. Não há serviço no ar.',
    ],
    tryTitle: 'Teste com uma mensagem sua',
    tryAction: 'Analisar uma mensagem',
    repoAction: 'Ver o código',
  },
  'en-US': {
    examplesTitle: 'What happens to each message',
    examplesNote: 'These are examples, but the risk and the outcome are what the rule engine returns for these texts. The rules read Portuguese only.',
    risk: {high: 'High risk', medium: 'Medium risk'},
    alerted: 'Trusted contact alerted',
    reviewed: 'Becomes a case for review, no alert',
    stepsTitle: 'How it works',
    steps: [
      {title: 'The person gives consent', detail: 'Without active consent, the message is dropped before any analysis.'},
      {title: 'The rules read the message', detail: 'Every signal found has a name and a weight. The sum is the risk.'},
      {title: 'The case shows up in the console', detail: 'From 40 points up, with the signals that counted.'},
      {title: 'The trusted contact is alerted', detail: 'Only for high risk, from 65 points. The sender never gets a reply.'},
    ],
    limitsTitle: 'What does not work yet',
    limits: [
      'Most scams do not trigger an alert. On the synthetic test set it was 20 out of 150, with no false alarm.',
      'WhatsApp runs on the unofficial Evolution API. The number can be blocked.',
      'This is a study project that runs on your computer. There is no hosted service.',
    ],
    tryTitle: 'Try it with your own message',
    tryAction: 'Analyze a message',
    repoAction: 'View the code',
  },
}

export default function Home(){
  const [locale] = useGuardianLocale()
  const copy = homeCopy[locale]

  return (
    <div className={styles.page}>
      <HeroSection />

      <section id="exemplos" className={styles.section}>
        <h2>{copy.examplesTitle}</h2>
        <p className={styles.note}>{copy.examplesNote}</p>
        <ul className={styles.examples}>
          {heroScenariosFor(locale).map(scenario=> (
            <li key={scenario.id}>
              <blockquote lang="pt-BR">{scenario.message}</blockquote>
              <p className={styles.verdict} data-risk={scenario.risk}>
                <strong>{copy.risk[scenario.risk]}</strong>
                <span>{scenario.alerted ? copy.alerted : copy.reviewed}</span>
              </p>
            </li>
          ))}
        </ul>
      </section>

      <section id="como-funciona" className={styles.section}>
        <h2>{copy.stepsTitle}</h2>
        <ol className={styles.steps}>
          {copy.steps.map(step=> (
            <li key={step.title}>
              <h3>{step.title}</h3>
              <p>{step.detail}</p>
            </li>
          ))}
        </ol>
      </section>

      <section id="limites" className={styles.section}>
        <h2>{copy.limitsTitle}</h2>
        <ul className={styles.limits}>
          {copy.limits.map(limit=> <li key={limit}>{limit}</li>)}
        </ul>
      </section>

      <section className={styles.closing}>
        <h2>{copy.tryTitle}</h2>
        <div className={styles.actions}>
          <Link href="/before-pix">{copy.tryAction}</Link>
          <a href="https://github.com/GabrielArcanjo777/cyberalerta-guardian">{copy.repoAction}</a>
        </div>
      </section>
    </div>
  )
}
