import { expect, test, type Page } from '@playwright/test'

const API = 'http://127.0.0.1:8000'
const SENHA = 'Senha-Forte-123!'
const GOLPE = 'Mãe, troquei de número. Preciso fazer um Pix urgente.'

const webhook = (id: string) => ({
  event: 'messages.upsert',
  data: { key: { id, remoteJid: '5511999990001@s.whatsapp.net', fromMe: false }, pushName: 'Golpista', message: { conversation: GOLPE } },
})

async function criarConta(page: Page) {
  const email = `teste-${Date.now()}-${Math.floor(Math.random() * 1e6)}@teste.local`
  await page.goto('/login')
  await page.getByRole('button', { name: 'Ainda não tenho conta' }).click()
  await page.getByLabel('Nome').fill('Gabriel')
  await page.getByLabel('E-mail').fill(email)
  await page.getByLabel('Senha', { exact: true }).fill(SENHA)
  await page.getByLabel('Repita a senha').fill(SENHA)
  await page.getByRole('button', { name: 'Criar conta' }).click()
  await expect(page).toHaveURL('/painel')
  return email
}

const semSobra = async (page: Page) =>
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(0)

test.beforeEach(async ({ request }) => {
  await request.delete(`${API}/cases/test`)
  await request.post(`${API}/consent/revoke`)
})

test('sem conta, vai para o login e depois volta para a tela pedida', async ({ page }) => {
  const email = await criarConta(page)
  await page.getByRole('button', { name: 'Sair' }).click()
  await expect(page).toHaveURL('/login')

  await page.goto('/whatsapp')
  await expect(page).toHaveURL('/login?depois=/whatsapp')
  await page.getByLabel('E-mail').fill(email)
  await page.getByLabel('Senha').fill('errada')
  await page.getByRole('button', { name: 'Entrar', exact: true }).click()
  await expect(page.getByRole('main').getByRole('alert')).toBeVisible()
  await page.getByLabel('Senha').fill(SENHA)
  await page.getByRole('button', { name: 'Entrar', exact: true }).click()
  await expect(page).toHaveURL('/whatsapp')
})

test('link de login não leva para fora do painel', async ({ page }) => {
  await criarConta(page)
  for (const destino of ['https://golpe.exemplo', '//golpe.exemplo', '/\\golpe.exemplo', 'javascript:alert(1)']) {
    await page.goto(`/login?depois=${encodeURIComponent(destino)}`)
    await expect(page).toHaveURL('/painel')
  }
})

test('casos de teste: carregar, abrir, decidir e apagar', async ({ page, isMobile }) => {
  await criarConta(page)
  await page.getByRole('button', { name: 'Carregar casos de teste' }).click()
  const itens = page.getByRole('list', { name: 'Casos' }).getByRole('button')
  await expect.poll(() => itens.count()).toBeGreaterThanOrEqual(7)
  await expect(page.getByRole('heading', { level: 1 })).toContainText('casos esperam por você.')
  await semSobra(page)

  await itens.filter({ hasText: 'Banco XYZ' }).click()
  const caso = page.getByRole('article')
  await expect(caso.getByRole('heading', { name: 'Tem cara de golpe' })).toBeVisible()
  await expect(caso.getByText('caso de teste')).toBeVisible()
  await expect(caso.locator('mark').first()).toHaveText('seu cartão foi clonado')
  await expect(caso.getByText('Simulado, nada saiu daqui')).toBeVisible()
  await semSobra(page)

  await caso.getByRole('button', { name: 'Era golpe' }).click()
  await expect(caso.getByText('Você marcou: era golpe.')).toBeVisible()
  await expect(caso.getByText('Marcado como golpe.')).toBeVisible()
  if (isMobile) await caso.getByRole('button', { name: 'Voltar para a lista' }).click()
  await expect(itens.filter({ hasText: 'Banco XYZ' })).toContainText('Era golpe')

  await page.getByRole('button', { name: 'Apagar casos de teste' }).click()
  await expect(page.getByText('caso de teste', { exact: true })).toHaveCount(0)
})

test('autorizar, receber um golpe, avisar em simulação e retirar a autorização', async ({ page, request, isMobile }, info) => {
  await criarConta(page)
  const id = `${info.project.name}-${Date.now()}`
  expect((await (await request.post(`${API}/webhook/evolution`, { data: webhook(id) })).json()).outcome).toBe('no_consent')

  await page.getByRole('link', { name: 'Autorizar e conectar' }).click()
  await page.getByLabel('Nome da pessoa').fill('Dona Lúcia')
  await page.getByLabel('Nome do contato de confiança').fill('Gabriel')
  await page.getByRole('button', { name: 'Autorizar' }).click()
  await expect(page.getByTestId('autorizacao')).toHaveText('Autorizado por Dona Lúcia.')
  await page.getByLabel('WhatsApp do contato de confiança').fill('+55 21 99999-0000')
  await page.getByRole('button', { name: 'Salvar número' }).click()
  await expect(page.getByText('Número salvo.')).toBeVisible()
  await expect(page.getByTestId('envio')).toContainText('Envio simulado')
  await semSobra(page)

  expect((await (await request.post(`${API}/webhook/evolution`, { data: webhook(id) })).json()).alert).toBe('simulated')
  await page.getByRole('link', { name: 'Casos' }).click()
  if (isMobile) await page.getByRole('list', { name: 'Casos' }).getByRole('button').first().click()
  const caso = page.getByRole('article')
  await expect(caso.getByRole('blockquote')).toHaveText(GOLPE)
  await expect(caso.getByText('Alerta Guardian: Dona Lúcia recebeu')).toBeVisible()
  await expect(page.getByText('Golpista')).toHaveCount(0)

  await page.getByRole('link', { name: 'WhatsApp' }).click()
  await page.getByRole('button', { name: 'Retirar autorização' }).click()
  await expect(page.getByTestId('autorizacao')).toHaveText('Ainda não autorizado.')
  expect((await (await request.post(`${API}/webhook/evolution`, { data: webhook(`${id}-2`) })).json()).outcome).toBe('no_consent')
})

test('caso novo não toma o lugar do que está aberto', async ({ page, request, isMobile }, info) => {
  test.skip(isMobile, 'no celular a lista e o caso ficam em telas separadas')
  await criarConta(page)
  await request.post(`${API}/consent/accept`, { data: { protected_person_alias: 'Dona Lúcia', guardian_alias: 'Gabriel' } })
  const chega = async (id: string, texto: string) => {
    const corpo = webhook(`${info.project.name}-${Date.now()}-${id}`)
    corpo.data.message.conversation = texto
    expect((await (await request.post(`${API}/webhook/evolution`, { data: corpo })).json()).outcome).toBe('case')
  }
  await chega('a', 'Troquei de número, faz um Pix urgente. Primeiro')
  await page.goto('/painel')
  await expect(page.getByRole('article').getByRole('blockquote')).toContainText('Primeiro')
  await chega('b', 'Troquei de número, faz um Pix urgente. Segundo')
  await expect(page.getByRole('list', { name: 'Casos' })).toContainText('Segundo', { timeout: 15_000 })
  await expect(page.getByRole('article').getByRole('blockquote')).toContainText('Primeiro')
})

test('envio real não liga sem login obrigatório na API', async ({ page }) => {
  await criarConta(page)
  await page.goto('/whatsapp')
  await page.getByLabel('WhatsApp do contato de confiança').fill('+5521999990000')
  await page.getByRole('button', { name: 'Salvar número' }).click()
  await page.getByRole('button', { name: 'Ligar envio de verdade' }).click()
  await page.getByRole('button', { name: 'Ligar envio real' }).click()
  await expect(page.getByText('AUTH_REQUIRE_SENSITIVE_ROUTES')).toBeVisible()
  await expect(page.getByTestId('envio')).toContainText('Envio simulado')
})

test('telas antigas levam para o painel', async ({ request }) => {
  for (const tela of ['', 'dashboard', 'pilot', 'global', 'help-network', 'family-console', 'before-pix']) {
    const resposta = await request.get(`/${tela}`, { maxRedirects: 0 })
    expect(resposta.headers().location, tela).toBe('/painel')
  }
})
