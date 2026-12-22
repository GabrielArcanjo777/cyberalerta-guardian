// As mesmas contas do backend e do app Android, com o mesmo regras.json.
// Roda aqui no navegador: a mensagem não é enviada para lugar nenhum.
export async function carregarRegras(url = './regras.json') {
  const dados = await (await fetch(url)).json()
  const regras = dados.regras.map((regra) => ({
    ...regra,
    padroes: regra.padroes.map((padrao) => new RegExp(padrao, 'g')),
  }))
  return (mensagem) => analisar(mensagem, regras, dados)
}

function analisar(mensagem, regras, dados) {
  const { texto, inicio, fim } = semAcento(mensagem)
  const achadas = []
  const trechos = []
  for (const regra of regras) {
    const usos = regra.padroes.flatMap((padrao) => [...texto.matchAll(padrao)])
    if (!usos.length) continue
    achadas.push(regra)
    for (const uso of usos) trechos.push([inicio[uso.index], fim[uso.index + uso[0].length - 1]])
  }
  const pontos = Math.min(100, achadas.reduce((soma, regra) => soma + regra.peso, 0))
  const nivel = pontos >= dados.alertaAPartirDe ? 'alto' : pontos >= dados.casoAPartirDe ? 'medio' : 'baixo'
  const conselhos = achadas.map((regra) => regra.conselho).filter(Boolean)
  return {
    pontos,
    nivel,
    sinais: achadas.map(({ id, nome, peso }) => ({ id, nome, peso })),
    trechos: juntar(trechos),
    passos: nivel === 'baixo' ? dados.conselhos.baixo : [...dados.conselhos.risco, ...conselhos],
    jaAconteceu: dados.conselhos.jaAconteceu,
  }
}

/** Minúsculas, sem acento e só ASCII, lembrando de onde veio cada letra do original. */
function semAcento(original) {
  let texto = ''
  const inicio = []
  const fim = []
  let posicao = 0
  for (const letra of original) {
    const limpa = letra.normalize('NFKD').toLowerCase().replace(/[\p{M}\p{Cf}]/gu, '').replace(/[^ -~]/gu, ' ')
    for (let i = 0; i < limpa.length; i += 1) {
      inicio.push(posicao)
      fim.push(posicao + letra.length)
    }
    texto += limpa
    posicao += letra.length
  }
  return { texto, inicio, fim }
}

function juntar(trechos) {
  const juntos = []
  for (const [de, ate] of trechos.sort((a, b) => a[0] - b[0])) {
    const ultimo = juntos.at(-1)
    if (ultimo && de <= ultimo[1]) ultimo[1] = Math.max(ultimo[1], ate)
    else juntos.push([de, ate])
  }
  return juntos
}
