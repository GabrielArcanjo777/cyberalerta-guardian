import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

const SITE = 'http://127.0.0.1:8090/'
const CONFERENCIA = readFileSync('../backend/app/rules/conferencia/conferencia.jsonl', 'utf8').trim().split('\n').map((l) => JSON.parse(l))

test('dá os mesmos pontos do backend em todas as mensagens de teste', async ({ page }) => {
  await page.goto(SITE)
  const pontos = await page.evaluate(async (textos) => {
    const modulo = '/regras.js'
    const { carregarRegras } = await import(modulo)
    const analisar = await carregarRegras()
    return textos.map((texto) => analisar(texto).pontos)
  }, CONFERENCIA.map((item) => item.texto as string))
  expect(CONFERENCIA.length).toBeGreaterThanOrEqual(311)
  expect(pontos).toEqual(CONFERENCIA.map((item) => item.pontos))
})

test('analisa a mensagem da pessoa sem mandar nada para fora', async ({ page }) => {
  await page.goto(SITE)
  await expect(page.getByRole('heading', { name: 'Tem cara de golpe' })).toBeVisible()

  const pedidos: string[] = []
  page.on('request', (pedido) => pedidos.push(pedido.url()))
  await page.getByRole('button', { name: 'Limpar e colar a minha' }).click()
  await expect(page.locator('#resultado')).toBeHidden()
  await page.getByLabel('Mensagem recebida').fill('Você ganhou um prêmio! Resgate aqui: bit.ly/xz9-premio')
  await page.getByRole('button', { name: 'Analisar' }).click()

  await expect(page.getByRole('heading', { name: 'Desconfie desta mensagem' })).toBeVisible()
  await expect(page.locator('#pontos')).toHaveText('45')
  await expect(page.locator('mark')).toHaveText(['Você ganhou', 'bit.ly/'])
  await page.getByText('Já paguei ou passei o código').click()
  await expect(page.getByText('peça a devolução pelo MED')).toBeVisible()
  expect(pedidos).toEqual([])
})

test('conversa comum não assusta ninguém', async ({ page }) => {
  await page.goto(SITE)
  await page.getByRole('button', { name: 'Conversa comum' }).click()
  await expect(page.getByRole('heading', { name: 'Nenhum sinal forte' })).toBeVisible()
  await expect(page.getByText('Já paguei ou passei o código')).toBeHidden()
})

test('todas as imagens e links internos existem e a página cabe na tela', async ({ page, request }) => {
  await page.goto(SITE)
  const internos = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>('[src],link[href]')].map((e) => e.getAttribute('src') ?? e.getAttribute('href')!).filter((u) => u.startsWith('./')))
  for (const url of internos) expect((await request.get(new URL(url, SITE).href)).status(), url).toBe(200)
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(0)
})
