import React from 'react'
import Card from '@/components/Card'

export default function ProofOfTrust({items}:{items:string[]}){
  return (
    <Card>
      <h3 className="text-xl font-bold tracking-tight text-slate-950">Como confirmar quem é</h3>
      <ul className="mt-4 list-disc space-y-2 pl-6 text-base leading-7 text-slate-700">
        {items.map(item=> <li key={item}>{item}</li>)}
      </ul>
    </Card>
  )
}
