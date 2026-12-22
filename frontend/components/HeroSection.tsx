"use client"

import Link from 'next/link'
import {useEffect, useState} from 'react'
import {usePrefersReducedMotion} from '@/components/usePrefersReducedMotion'
import {useGuardianLocale, type Locale} from '@/lib/i18n'
import {heroScenariosFor, type HeroScenario} from '@/lib/heroScenarios'
import styles from './HeroSection.module.css'

type HeroCopy = {
  aria:string
  titleLines:string[]
  subtitle:string
  primaryCta:string
  secondaryCta:string
  phoneTitle:string
  phoneInvariant:string
  phoneSubtitle:string
  phoneInboundLabel:string
  phoneCaptured:string
  phoneFooter:string
}

const heroCopy:Record<Locale, HeroCopy> = {
  'pt-BR': {
    aria:'CyberAlerta — proteção contra golpes no WhatsApp',
    titleLines:['Proteja sua', 'família de golpes', 'no WhatsApp'],
    subtitle:'O Guardian lê as mensagens de um número autorizado e avisa alguém de confiança quando encontra sinais de golpe: Pix urgente, falso banco, pedido de código.',
    primaryCta:'Ver demonstração',
    secondaryCta:'Conectar WhatsApp',
    phoneTitle:'Monitoramento Guardian',
    phoneInvariant:'Nenhuma resposta enviada ao remetente.',
    phoneSubtitle:'Somente leitura · análise silenciosa',
    phoneInboundLabel:'Mensagem recebida',
    phoneCaptured:'Capturada para análise às 14:22',
    phoneFooter:'Único destino permitido: contato de confiança',
  },
  'en-US': {
    aria:'CyberAlerta — protection against WhatsApp scams',
    titleLines:['Protect your', 'family from scams', 'on WhatsApp'],
    subtitle:'Guardian reads messages from an authorized number and warns someone you trust when it finds scam signals: urgent Pix, fake bank, code requests.',
    primaryCta:'See demo',
    secondaryCta:'Connect WhatsApp',
    phoneTitle:'Guardian monitoring',
    phoneInvariant:'No reply sent to the sender.',
    phoneSubtitle:'Read-only · silent analysis',
    phoneInboundLabel:'Inbound message',
    phoneCaptured:'Captured for analysis at 14:22',
    phoneFooter:'Only allowed destination: trusted contact',
  },
}

function RadarBackdrop({reduceMotion}:{reduceMotion:boolean}){
  return (
    <div className={styles.radarBackdrop} aria-hidden="true">
      <svg className={styles.radarSvg} viewBox="0 0 400 400" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="200" cy="200" r="185" stroke="rgba(20,184,166,0.06)" strokeWidth="0.5" />
        <circle cx="200" cy="200" r="130" stroke="rgba(20,184,166,0.08)" strokeWidth="0.5" />
        <circle cx="200" cy="200" r="75" stroke="rgba(20,184,166,0.12)" strokeWidth="0.5" />
        <line x1="200" y1="10" x2="200" y2="390" stroke="rgba(20,184,166,0.04)" strokeWidth="0.5" />
        <line x1="10" y1="200" x2="390" y2="200" stroke="rgba(20,184,166,0.04)" strokeWidth="0.5" />
        {!reduceMotion && (
          <g className={styles.scanSweep}>
            <line x1="200" y1="200" x2="200" y2="15" stroke="rgba(20,184,166,0.15)" strokeWidth="0.5" />
          </g>
        )}
      </svg>
    </div>
  )
}

function SentinelMockup({reduceMotion, scenario, cycleKey, copy}:{reduceMotion:boolean; scenario:HeroScenario; cycleKey:number; copy:HeroCopy}){
  const toneColor = scenario.risk === 'high' ? '#ff5c64' : '#f59e0b'
  return (
    <div className={styles.mockupContainer} aria-hidden="true">
      <RadarBackdrop reduceMotion={reduceMotion} />
      <div className={styles.phoneFrame}>
        <div className={styles.phoneNotch} />
        <div className={styles.phoneScreen}>
          <div className={styles.phoneStatus}>
            <span className={styles.phoneTime}>14:22</span>
            <span className={styles.phoneIcons}>●●●○○  ▮▮▮</span>
          </div>
          <div className={styles.chatHeader}>
            <div className={styles.monitorAvatar}>G</div>
            <div className={styles.chatHeaderInfo}>
              <div className={styles.chatName}>{copy.phoneTitle}</div>
              <div className={styles.chatSubtitle}>{copy.phoneSubtitle}</div>
            </div>
            <div className={styles.trustBadge}>🛡</div>
          </div>
          <div key={cycleKey} className={`${styles.chatBody} ${styles.chatCycle}`}>
            <span className={styles.chatRiskTag} style={{color: toneColor, borderColor: toneColor}}>
              {scenario.tag}
            </span>
            <div className={styles.inboundMessageCard}>
              <span className={styles.inboundLabel}>{copy.phoneInboundLabel}</span>
              <span className={styles.inboundMessageText}>{scenario.message}</span>
              <span className={styles.inboundMeta}>{copy.phoneCaptured}</span>
            </div>
            <div
              className={styles.systemIntervention}
              style={{
                borderColor: toneColor,
                borderLeftColor: toneColor,
                background: scenario.alerted ? '#fdecec' : '#fff8e8',
              }}
            >
              <div className={styles.interventionIcon} style={{background: toneColor}}>
                {scenario.alerted ? '!' : '◷'}
              </div>
              <div className={styles.interventionText} style={{color: scenario.alerted ? '#7f1d1d' : '#6b3f06'}}>
                {scenario.outcome}
              </div>
            </div>
            <div
              className={styles.systemIntervention}
              style={{marginTop: 10, borderColor: '#14b8a6', borderLeftColor: '#14b8a6', background: '#eefaf6', boxShadow: '5px 5px 0 rgba(20,184,166,0.1)'}}
            >
              <div className={styles.interventionIcon} style={{background: '#14b8a6'}}>✓</div>
              <div className={styles.interventionText} style={{color: '#0f5147'}}>{copy.phoneInvariant}</div>
            </div>
          </div>
          <div className={styles.monitorFooter}>
            <span aria-hidden="true">🔒</span>
            <span>{copy.phoneFooter}</span>
          </div>
        </div>
      </div>
    </div>
  )
}

export default function HeroSection(){
  const reduceMotion = usePrefersReducedMotion()
  const [locale] = useGuardianLocale()
  const copy = heroCopy[locale]
  const scenarios = heroScenariosFor(locale)
  const [index, setIndex] = useState(0)
  const [mounted, setMounted] = useState(false)

  // Trigger animation after mount to avoid flash
  useEffect(() => {
    const raf = requestAnimationFrame(() => setMounted(true))
    return () => cancelAnimationFrame(raf)
  }, [])

  useEffect(()=>{
    if(reduceMotion) return
    const id = setInterval(()=>setIndex(i=>(i + 1) % scenarios.length), 4200)
    return ()=>clearInterval(id)
  },[reduceMotion, scenarios.length])

  const scenario = scenarios[index % scenarios.length]

  return (
    <section id="plataforma" className={styles.hero} aria-label={copy.aria} data-mounted={mounted ? 'true' : undefined}>

      <div className={styles.inner}>
        <div className={styles.copy}>
          <h1 className={styles.title}>
            {copy.titleLines.map((line, i)=>(
              <span key={line} className={styles.titleLine}>
                <span
                  className={styles.titleLineInner}
                  style={{animationDelay: `${120 + i * 110}ms`}}
                >
                  {line}
                </span>
              </span>
            ))}
          </h1>
          <p className={styles.subtitle}>{copy.subtitle}</p>
          <div className={styles.actions}>
            <Link href="/assisted-demo" className={styles.primaryCta}>{copy.primaryCta}</Link>
            <Link href="/whatsapp-setup" className={styles.secondaryCta}>{copy.secondaryCta}</Link>
          </div>
        </div>

        <div className={styles.visual}>
          <SentinelMockup reduceMotion={reduceMotion} scenario={scenario} cycleKey={index} copy={copy} />
        </div>
      </div>
    </section>
  )
}
