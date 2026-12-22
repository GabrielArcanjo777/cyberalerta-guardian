"use client"

import React, {useEffect, useState} from 'react'
import Button from '@/components/Button'
import {getConsentStatus, postConsentAccept, postConsentRevoke} from '@/lib/api'
import type {ConsentStatusResponse} from '@/lib/types'
import styles from './ConsentSection.module.css'

/** Opt-in da pessoa protegida. Sem ele o webhook descarta as mensagens. */
export default function ConsentSection(){
  const [consent, setConsent] = useState<ConsentStatusResponse['record'] | null>(null)
  const [alias, setAlias] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(()=>{
    getConsentStatus()
      .then(({record})=>{
        setConsent(record)
        if(record.accepted_at) setAlias(record.protected_person_alias)
      })
      .catch(()=>setError('Não foi possível ler o consentimento. Confirme se a API está no ar e recarregue a página.'))
  },[])

  const active = consent?.status === 'active' && consent.bot_active

  async function run(action:()=>Promise<ConsentStatusResponse>){
    setSaving(true)
    setError('')
    try{
      setConsent((await action()).record)
    }catch{
      setError('Não foi possível salvar o consentimento. Tente de novo.')
    }finally{
      setSaving(false)
    }
  }

  function accept(){
    const name = alias.trim()
    if(!name){
      setError('Escreva o nome da pessoa protegida.')
      return
    }
    void run(()=>postConsentAccept({protected_person_alias: name, channel_provider: 'evolution'}))
  }

  return (
    <section className={styles.section} aria-labelledby="consent-title">
      <h2 id="consent-title" className={styles.title}>Consentimento</h2>
      <p className={styles.text}>
        Sem autorização, as mensagens que chegam são descartadas sem análise e sem registro do conteúdo.
      </p>
      <p className={styles.status} data-testid="consent-status" data-active={active}>
        {active
          ? `Análise autorizada por ${consent.protected_person_alias}.`
          : 'Análise parada: falta autorização.'}
      </p>
      <label className={styles.label} htmlFor="consent-alias">Nome da pessoa protegida</label>
      <input
        id="consent-alias"
        className={styles.input}
        value={alias}
        maxLength={60}
        onChange={event=>{ setAlias(event.target.value); setError('') }}
      />
      <p className={styles.text}>É o nome que aparece no alerta ao contato de confiança.</p>
      {error && <p role="alert" className={styles.error}>{error}</p>}
      <div className={styles.actions}>
        <Button onClick={accept} disabled={saving}>
          {active ? 'Salvar nome' : 'Autorizar análise'}
        </Button>
        {active && (
          <Button variant="ghost" onClick={()=>void run(()=>postConsentRevoke({reason: 'Revogado em Conectar WhatsApp.'}))} disabled={saving}>
            Revogar autorização
          </Button>
        )}
      </div>
    </section>
  )
}
