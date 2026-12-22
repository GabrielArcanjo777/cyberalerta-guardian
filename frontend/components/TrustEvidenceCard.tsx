import React from 'react'
import Card from '@/components/Card'

export default function TrustEvidenceCard({evidence}:{evidence:string[]}){
  return (
    <Card>
      <h3 className="text-xl font-bold tracking-tight text-slate-950">Sinais encontrados</h3>
      <ul className="mt-4 grid gap-3 sm:grid-cols-2">
        {evidence.map(item=> (
          <li key={item} className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm font-medium text-slate-700">
            {item}
          </li>
        ))}
      </ul>
    </Card>
  )
}
