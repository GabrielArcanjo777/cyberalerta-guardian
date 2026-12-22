import React from 'react'

// O backend usa estes textos como chave, sem acento.
const labels:Record<string, string> = {
  'vinculo familiar': 'vínculo familiar',
  urgencia: 'urgência',
  'numero novo': 'número novo',
  'pedido para nao ligar': 'pedido para não ligar',
}

export default function ManipulationBadges({items}:{items:string[]}){
  return (
    <ul className="flex flex-wrap gap-2" aria-label="Sinais no texto">
      {items.map(item=> (
        <li key={item} className="rounded border border-white/25 px-3 py-1 text-sm font-medium text-white">
          {labels[item] ?? item}
        </li>
      ))}
    </ul>
  )
}
