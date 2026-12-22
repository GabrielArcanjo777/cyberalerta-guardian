import React from 'react'

export default function Card({children, className=''}:{children:React.ReactNode, className?:string}){
  return <div className={`enterprise-card guardian-panel app-card app-panel rounded-md p-5 text-slate-100 ${className}`.trim()}>{children}</div>
}
