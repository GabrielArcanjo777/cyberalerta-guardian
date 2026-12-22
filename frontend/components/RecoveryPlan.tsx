import React from 'react'
import Card from '@/components/Card'
import type {RecoveryResponse} from '@/lib/types'

export default function RecoveryPlan({result}:{result:RecoveryResponse}){
  return (
    <div data-testid="recovery-plan" className="space-y-5">
      <Card>
        <h2 className="text-2xl font-black tracking-tight text-slate-950">Plano de recuperação</h2>
        <p className="mt-2 text-base leading-7 text-slate-700">{result.summary}</p>
        <h3 className="mt-6 text-lg font-bold text-slate-950">Faça agora, nesta ordem</h3>
        <ol className="mt-3 list-decimal space-y-2 pl-6 text-base leading-7 text-slate-700">
          {result.immediate_steps.map(step=> <li key={step}>{step}</li>)}
        </ol>
        <h3 className="mt-6 text-lg font-bold text-slate-950">Depois, confira</h3>
        <ul className="mt-3 list-disc space-y-2 pl-6 text-base leading-7 text-slate-700">
          {result.checklist.map(item=> <li key={item}>{item}</li>)}
        </ul>
      </Card>
      <Card className="border-amber-200 bg-amber-50">
        <p className="text-sm font-semibold leading-6 text-slate-800">{result.disclaimer}</p>
      </Card>
    </div>
  )
}
