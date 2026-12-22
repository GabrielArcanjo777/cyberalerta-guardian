"use client"

import React, {useCallback, useEffect, useState} from 'react'
import {getChannelHealth, type ChannelHealth} from '@/lib/api'
import Button from '@/components/Button'
import Card from '@/components/Card'
import {AppCardTitle, AppSectionTitle} from '@/components/AppPrimitives'
import {PageHeader, PageShell} from '@/components/CommandCenter'

const notBuilt = [
  ['Leitura de print (OCR)', 'Cole o texto do print em Enviar mensagem suspeita.'],
  ['E-mail', 'Nenhuma caixa de entrada é acessada.'],
  ['Extensão do navegador', 'O histórico de navegação não é lido.'],
  ['WhatsApp Business oficial', 'O canal atual usa a Evolution API, que não é oficial.'],
]

const stateLabel:Record<ChannelHealth['state'], string> = {
  ready: 'Ativo',
  not_configured: 'Não configurado',
  offline: 'Sem resposta',
}

const stateClass:Record<ChannelHealth['state'], string> = {
  ready: 'app-status app-status-ready',
  not_configured: 'app-status app-status-simulated',
  offline: 'app-status app-status-high',
}

export default function IntegrationsPage(){
  const [channels,setChannels]=useState<ChannelHealth[] | null>(null)

  const load = useCallback(()=>{
    setChannels(null)
    getChannelHealth().then(setChannels)
  },[])

  useEffect(()=>{
    let active = true
    getChannelHealth().then(result=>{ if(active) setChannels(result) })
    return ()=>{ active = false }
  },[])

  return (
    <PageShell>
      <PageHeader
        title="Integrações"
        description="Estado de cada canal, lido do backend agora."
        detail="Com a simulação ligada, que é o padrão, nenhum canal envia mensagem."
      />

      <section>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <AppSectionTitle>Canais do backend</AppSectionTitle>
          <Button variant="ghost" onClick={load} disabled={channels === null}>
            {channels === null ? 'Consultando...' : 'Consultar de novo'}
          </Button>
        </div>
        <div className="mt-4 grid gap-4 md:grid-cols-3" aria-live="polite" aria-busy={channels === null}>
          {channels?.map(channel=> (
            <Card key={channel.id}>
              <div data-testid={`channel-${channel.id}`} data-state={channel.state}>
                <div className="flex items-start justify-between gap-3">
                  <AppCardTitle>{channel.name}</AppCardTitle>
                  <span className={stateClass[channel.state]}>{stateLabel[channel.state]}</span>
                </div>
                <p className="app-body-text mt-4">{channel.detail}</p>
              </div>
            </Card>
          ))}
        </div>
      </section>

      <Card>
        <AppSectionTitle>O que não existe neste projeto</AppSectionTitle>
        <ul className="mt-4 space-y-3">
          {notBuilt.map(([name, note])=> (
            <li key={name} className="app-body-text">
              <span className="font-semibold">{name}.</span> {note}
            </li>
          ))}
        </ul>
      </Card>
    </PageShell>
  )
}
