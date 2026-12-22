import React from 'react'

const levels:Record<string, {label:string; text:string; bar:string}> = {
  critical: {label: 'Crítico', text: 'text-red-300', bar: 'bg-red-500'},
  high: {label: 'Alto', text: 'text-amber-300', bar: 'bg-amber-500'},
  medium: {label: 'Médio', text: 'text-yellow-200', bar: 'bg-yellow-400'},
  low: {label: 'Baixo', text: 'text-emerald-300', bar: 'bg-emerald-500'},
}

export default function RiskScore({score,level}:{score:number,level:string}){
  const value = Math.max(0, Math.min(Number(score) || 0, 100))
  const {label, text, bar} = levels[level] ?? levels.medium

  return (
    <div className="rounded-lg border border-white/15 bg-black/40 p-5">
      <div className="flex items-baseline justify-between gap-4">
        <span className="text-base font-semibold text-white">Risco</span>
        <span className={`text-lg font-bold ${text}`}>{label}</span>
      </div>
      <p className="mt-2 text-white">
        <span className="text-5xl font-black tracking-tight">{value}</span> de 100
      </p>
      <div className="mt-4 h-2 overflow-hidden rounded-full bg-white/15">
        <div className={`h-full rounded-full ${bar}`} style={{width: `${value}%`}} />
      </div>
    </div>
  )
}
