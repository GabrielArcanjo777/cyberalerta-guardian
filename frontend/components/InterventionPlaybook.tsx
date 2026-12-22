import React from 'react'
import Card from '@/components/Card'
import type {InterventionPlaybook as Playbook} from '@/lib/types'

export default function InterventionPlaybook({playbook}:{playbook:Playbook}){
  return (
    <Card>
      <h3 className="text-xl font-bold tracking-tight text-slate-950">O que fazer</h3>
      <ol className="mt-4 list-decimal space-y-2 pl-6 text-base leading-7 text-slate-700">
        <li>{playbook.immediate_action}</li>
        <li>{playbook.verification}</li>
        <li>{playbook.family_escalation}</li>
        <li>{playbook.recovery_fallback}</li>
      </ol>
    </Card>
  )
}
