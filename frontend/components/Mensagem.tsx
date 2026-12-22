import type { Case } from '@/lib/api'

/** A mensagem como chegou, com marca-texto no que disparou as regras. */
export default function Mensagem({ caso }: { caso: Case }) {
  if (caso.message === null) {
    return (
      <p className="mensagem sem-texto">
        O texto não foi guardado. Para guardar, use <code>STORE_FULL_MESSAGE=true</code> no <code>.env</code>.
      </p>
    )
  }
  const partes = []
  let fim = 0
  for (const [de, ate] of caso.marks) {
    partes.push(caso.message.slice(fim, de), <mark key={de}>{caso.message.slice(de, ate)}</mark>)
    fim = ate
  }
  return <blockquote className="mensagem">{partes}{caso.message.slice(fim)}</blockquote>
}
