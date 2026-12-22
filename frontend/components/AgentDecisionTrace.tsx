import React from 'react'
import Card from '@/components/Card'
import type {AgentDecisionTraceItem} from '@/lib/types'

export default function AgentDecisionTrace({items}:{items:AgentDecisionTraceItem[]}){
  return (
    <Card>
      <h3 className="text-xl font-bold tracking-tight text-slate-950">Como o resultado foi montado</h3>
      <ol className="mt-4 space-y-3">
        {items.map((item, index)=> (
          <li key={item.agent} className="flex gap-3">
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-slate-300 text-sm font-bold text-slate-700">
              {index + 1}
            </span>
            <div>
              <p className="text-base text-slate-800">{item.decision}</p>
              <p className="text-sm text-slate-500">{item.agent}</p>
            </div>
          </li>
        ))}
      </ol>
    </Card>
  )
}
