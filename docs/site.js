import { carregarRegras } from './regras.js'

const VEREDITO = {
  alto: 'Tem cara de golpe',
  medio: 'Desconfie desta mensagem',
  baixo: 'Nenhum sinal forte',
}

const $ = (id) => document.getElementById(id)
const campo = $('mensagem')
const fundo = $('marcas')
const resultado = $('resultado')
const botao = $('analisar')

function pintar(texto, trechos = []) {
  const partes = []
  let fim = 0
  trechos.forEach(([de, ate], ordem) => {
    partes.push(texto.slice(fim, de))
    const marca = document.createElement('mark')
    marca.textContent = texto.slice(de, ate)
    marca.style.setProperty('--ordem', ordem)
    partes.push(marca)
    fim = ate
  })
  // O espaço no fim segura a altura quando o texto acaba em quebra de linha.
  partes.push(`${texto.slice(fim)}\u200b`)
  fundo.replaceChildren(...partes)
}

/** Conta de zero até os pontos, junto com a régua. */
let contagem
function contar(pontos) {
  cancelAnimationFrame(contagem)
  if (matchMedia('(prefers-reduced-motion: reduce)').matches || document.hidden) {
    $('pontos').textContent = pontos
    return
  }
  let inicio
  const quadro = (agora) => {
    inicio ??= agora
    const tempo = Math.min((agora - inicio) / 500, 1)
    $('pontos').textContent = Math.round(pontos * (1 - (1 - tempo) ** 3))
    if (tempo < 1) contagem = requestAnimationFrame(quadro)
  }
  quadro(performance.now())
}

function lista(elemento, itens) {
  elemento.replaceChildren(
    ...itens.map((item, ordem) => {
      const li = document.createElement('li')
      li.style.setProperty('--ordem', ordem)
      li.append(...[item].flat())
      return li
    }),
  )
}

function negrito(texto) {
  const b = document.createElement('b')
  b.textContent = texto
  return b
}

function mostrar(analise) {
  resultado.hidden = false
  resultado.dataset.nivel = analise.nivel
  resultado.style.setProperty('--pontos', analise.pontos)
  $('veredito').textContent = VEREDITO[analise.nivel]
  contar(analise.pontos)
  $('sinais-bloco').hidden = analise.sinais.length === 0
  lista($('sinais'), analise.sinais.map(({ nome, peso }) => [negrito(`+${peso}`), nome]))
  lista($('passos'), analise.passos)
  lista($('ja-aconteceu'), analise.jaAconteceu)
  $('ja').hidden = analise.nivel === 'baixo'
}

function limparResultado() {
  resultado.hidden = true
  document.querySelectorAll('[data-exemplo]').forEach((item) => item.removeAttribute('aria-pressed'))
}

function iniciar(analisar) {
  const rodar = () => {
    const texto = campo.value
    if (!texto.trim()) return campo.focus()
    const analise = analisar(texto)
    pintar(texto, analise.trechos)
    mostrar(analise)
  }

  campo.addEventListener('input', () => {
    pintar(campo.value)
    limparResultado()
  })
  $('analise').addEventListener('submit', (evento) => {
    evento.preventDefault()
    rodar()
    // No celular o resultado fica abaixo do teclado.
    campo.blur()
    resultado.scrollIntoView({ block: 'nearest' })
  })
  $('limpar').addEventListener('click', () => {
    campo.value = ''
    pintar('')
    limparResultado()
    campo.focus()
  })
  document.querySelectorAll('[data-exemplo]').forEach((exemplo) =>
    exemplo.addEventListener('click', () => {
      campo.value = exemplo.dataset.exemplo
      limparResultado()
      exemplo.setAttribute('aria-pressed', 'true')
      rodar()
    }),
  )
  botao.disabled = false
  rodar()
}

const grade = document.querySelector('.medida .grid')
grade.classList.add('espera')
new IntersectionObserver(([item], olho) => {
  if (!item.isIntersecting) return
  grade.classList.replace('espera', 'visto')
  olho.disconnect()
}, { threshold: 0.3 }).observe(grade.parentElement)

pintar(campo.value)
carregarRegras().then(iniciar, () => {
  $('erro').hidden = false
})
