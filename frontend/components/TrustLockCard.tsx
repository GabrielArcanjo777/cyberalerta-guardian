import React from 'react'

export default function TrustLockCard({activated,reason,message}:{activated:boolean,reason:string,message:string}){
  return (
    <div className="rounded-lg border border-white/15 bg-black/40 p-5 text-white">
      <p className="flex items-center gap-3 text-lg font-bold">
        <span aria-hidden="true" className={`h-3 w-3 rounded-full ${activated ? 'bg-red-400' : 'bg-emerald-400'}`} />
        {activated ? 'Pare e confirme' : 'Sem bloqueio'}
      </p>
      <p className="mt-3 text-base leading-7">{message}</p>
      <p className="mt-2 text-sm leading-6 text-slate-300">{reason}</p>
    </div>
  )
}
