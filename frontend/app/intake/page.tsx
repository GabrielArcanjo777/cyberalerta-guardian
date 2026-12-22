"use client"

import React, {useState} from 'react'
import Link from 'next/link'
import {postIntakeAnalyze, postRedactPreview} from '@/lib/api'
import AnalysisResult from '@/components/AnalysisResult'
import Button from '@/components/Button'
import Card from '@/components/Card'
import type {IntakeAnalysisResponse, RedactPreviewResponse} from '@/lib/types'
import {PageHeader, PageShell} from '@/components/CommandCenter'

const exampleMessage = 'Mãe, troquei de número. Faz um Pix urgente para essa chave: exemplo@email.com. Meu CPF é 123.456.789-00 e meu telefone é (21) 99999-9999.'

const actionOptions = [
  {value:'pix', label:'Pix'},
  {value:'link', label:'Link'},
  {value:'password', label:'Senha'},
  {value:'document', label:'Documento'},
  {value:'app', label:'App remoto'},
  {value:'sms_code', label:'Código SMS'},
]

const maskedLabels:Record<string, string> = {
  EMAIL: 'e-mail',
  CPF: 'CPF',
  TELEFONE: 'telefone',
  CARTAO: 'cartão',
  NUMERO: 'número',
}

const fieldClass = 'h-12 w-full rounded-md border border-slate-300 bg-white px-3 text-base text-slate-900 focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-200'
const requestError = 'O backend não respondeu, então nada foi analisado. Confirme se a API está no ar e tente de novo.'

export default function IntakePage(){
  const [content,setContent]=useState(exampleMessage)
  const [consent,setConsent]=useState(false)
  const [mask,setMask]=useState(true)
  const [userName,setUserName]=useState('Dona Lúcia')
  const [contactName,setContactName]=useState('Gabriel')
  const [actionType,setActionType]=useState('pix')
  const [preview,setPreview]=useState<RedactPreviewResponse | null>(null)
  const [result,setResult]=useState<IntakeAnalysisResponse | null>(null)
  const [loading,setLoading]=useState<'preview' | 'analyze' | null>(null)
  const [error,setError]=useState('')

  function editContent(value:string){
    setContent(value)
    setPreview(null)
    setResult(null)
    setError('')
  }

  async function run(kind:'preview' | 'analyze', action:()=>Promise<void>){
    if(!content.trim()){
      setError('Cole a mensagem que você quer analisar.')
      return
    }
    setError('')
    setLoading(kind)
    try{
      await action()
    }catch{
      setPreview(null)
      setResult(null)
      setError(requestError)
    }finally{
      setLoading(null)
    }
  }

  function onPreview(){
    void run('preview', async ()=>{
      setResult(null)
      setPreview(await postRedactPreview(content))
    })
  }

  function onAnalyze(){
    if(!consent){
      setError('Marque que você quer compartilhar este trecho para continuar.')
      return
    }
    void run('analyze', async ()=>{
      setPreview(null)
      setResult(await postIntakeAnalyze({
        content,
        user_consent: consent,
        redaction_requested: mask,
        user_name: userName.trim() || 'Pessoa protegida',
        trusted_contact_name: contactName.trim() || 'Contato de confiança',
        action_type: actionType,
      }))
    })
  }

  const shownText = result?.redacted_content ?? preview?.redacted_content
  const maskedItems = result?.privacy_report.sensitive_items_masked ?? preview?.items_masked ?? []

  return (
    <PageShell className="guardian-light-page">
      <PageHeader
        title="Enviar mensagem suspeita"
        description="Cole só o trecho que você quer analisar. O texto não é gravado."
        detail="Não cole senhas nem códigos reais."
      />

      <Card>
        <div className="space-y-5">
          <label className="block">
            <span className="mb-2 block text-sm font-semibold text-slate-700">Mensagem suspeita</span>
            <textarea
              value={content}
              onChange={event=>editContent(event.target.value)}
              rows={6}
              maxLength={4000}
              className="w-full rounded-md border border-slate-300 bg-white p-4 text-base leading-6 text-slate-900 focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-200"
            />
          </label>

          <div className="grid gap-4 sm:grid-cols-3">
            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-slate-700">Quem recebeu</span>
              <input value={userName} maxLength={80} onChange={event=>setUserName(event.target.value)} className={fieldClass} />
            </label>
            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-slate-700">Contato de confiança</span>
              <input value={contactName} maxLength={80} onChange={event=>setContactName(event.target.value)} className={fieldClass} />
            </label>
            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-slate-700">O que a mensagem pede</span>
              <select value={actionType} onChange={event=>setActionType(event.target.value)} className={fieldClass}>
                {actionOptions.map(option=> <option key={option.value} value={option.value}>{option.label}</option>)}
              </select>
            </label>
          </div>

          <div className="space-y-3">
            <label className="flex items-start gap-3">
              <input type="checkbox" checked={mask} onChange={event=>setMask(event.target.checked)} className="mt-0.5 h-5 w-5" />
              <span className="text-sm leading-6 text-slate-700">Esconder CPF, telefone, e-mail, cartão e números antes da análise</span>
            </label>
            <label className="flex items-start gap-3">
              <input type="checkbox" checked={consent} onChange={event=>{ setConsent(event.target.checked); setError('') }} className="mt-0.5 h-5 w-5" />
              <span className="text-sm leading-6 text-slate-700">Quero compartilhar este trecho para análise</span>
            </label>
          </div>

          {error && <p role="alert" className="rounded-md border border-red-400/50 bg-red-950/50 p-3 text-sm font-semibold text-red-200">{error}</p>}

          <div className="grid gap-3 sm:grid-cols-2">
            <Button type="button" variant="ghost" onClick={onPreview} disabled={loading !== null} className="h-12">
              {loading === 'preview' ? 'Escondendo dados...' : 'Ver texto sem os dados'}
            </Button>
            <Button type="button" onClick={onAnalyze} disabled={loading !== null} className="h-12">
              {loading === 'analyze' ? 'Analisando...' : 'Analisar mensagem'}
            </Button>
          </div>
        </div>
      </Card>

      {shownText && (
        <Card>
          <h2 className="text-xl font-bold tracking-tight text-slate-950">
            {result ? 'Texto analisado' : 'Texto sem os dados'}
          </h2>
          <p data-testid="intake-text" className="mt-3 whitespace-pre-wrap text-base leading-7 text-slate-700">{shownText}</p>
          <p className="mt-3 text-sm text-slate-600">
            {maskedItems.length
              ? `Escondido: ${maskedItems.map(item=>maskedLabels[item] ?? item).join(', ')}.`
              : 'Nenhum dado foi escondido.'}
          </p>
        </Card>
      )}

      {result && <AnalysisResult analysis={result.analysis} />}

      <p className="text-sm text-slate-600">
        Quer testar como conversa? <Link href="/chatbot-demo" className="font-semibold text-teal-700 underline">Abrir o chat simulado</Link>
      </p>
    </PageShell>
  )
}
