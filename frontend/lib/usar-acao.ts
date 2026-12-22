import { useState } from 'react'

/** Roda uma chamada à API guardando se está em andamento e o erro, se houver. */
export function useAcao() {
  const [ocupado, setOcupado] = useState(false)
  const [erro, setErro] = useState('')

  async function rodar(acao: () => Promise<void>) {
    setOcupado(true)
    setErro('')
    try {
      await acao()
    } catch (falha) {
      setErro(falha instanceof Error ? falha.message : 'Não deu certo. Tente de novo.')
    } finally {
      setOcupado(false)
    }
  }

  return { ocupado, erro, setErro, rodar }
}
