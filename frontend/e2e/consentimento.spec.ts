import {test, expect} from '@playwright/test'
import {mockAuth} from './auth-helpers'

// O consentimento é um só por instalação: os dois testes não podem rodar juntos.
test.describe.configure({mode: 'serial'})

/**
 * Do cadastro à decisão, sem simular login nem API: é o caminho que uma pessoa
 * faz na primeira vez que abre o projeto.
 */
test('conta nova → consentimento → golpe chega → caso no console → decisão', async ({page, request}) => {
  test.setTimeout(90_000)
  const api = process.env.PLAYWRIGHT_API_URL ?? 'http://127.0.0.1:8000'
  const run = Date.now()
  const senha = `Senha-de-teste-${run}!`

  await page.goto('/login?redirect=/whatsapp-setup')
  await page.waitForLoadState('networkidle')
  await page.getByRole('button', {name: 'Criar conta'}).first().click()
  await page.getByLabel('Nome').fill('Pessoa de Teste')
  await page.getByLabel('E-mail').fill(`teste-${run}@teste.local`)
  await page.getByLabel('Senha', {exact: true}).fill(senha)
  await page.getByLabel('Confirmar senha').fill(senha)
  await page.locator('form').getByRole('button', {name: 'Criar conta'}).click()
  await expect(page).toHaveURL(/\/whatsapp-setup$/)

  await page.getByLabel('Nome da pessoa protegida').fill(`Lúcia ${run}`)
  await page.getByRole('button', {name: /Autorizar análise|Salvar nome/}).click()
  await expect(page.getByTestId('consent-status')).toContainText(`Análise autorizada por Lúcia ${run}`)

  const resposta = await request.post(`${api}/webhook/evolution`, {
    data: {
      event: 'MESSAGES_UPSERT',
      instance: 'demo',
      data: {
        key: {id: `fluxo-${run}`, remoteJid: '5511999990001@s.whatsapp.net', fromMe: false},
        pushName: 'Desconhecido',
        messageTimestamp: 1780000000,
        message: {conversation: 'Banco XYZ: seu cartão foi bloqueado. Envie o código do SMS para desbloquear.'},
      },
    },
  })
  expect(await resposta.json()).toMatchObject({risk_score: 65, case_created: true, guardian_notified: true})

  await page.goto('/family-console')
  const caso = page.getByRole('button', {name: new RegExp(`Lúcia ${run}`)})
  await caso.first().click()
  await page.getByRole('button', {name: 'Confirmar golpe'}).click()
  await expect(page.getByText(/Último: Confirmar golpe/)).toBeVisible()

  await page.goto('/whatsapp-setup')
  await page.getByRole('button', {name: 'Revogar autorização'}).click()
  await expect(page.getByTestId('consent-status')).toContainText('falta autorização')
})

const DESCARTADA = {ignored: true, case_created: false}
const PUSH_NAME = 'Pode ignorar este alerta'

test('opt-in em /whatsapp-setup liga e desliga a análise do webhook', async ({page, request}) => {
  const api = process.env.PLAYWRIGHT_API_URL ?? 'http://127.0.0.1:8000'
  const receber = async (id: string) => (await request.post(`${api}/webhook/evolution`, {
    data: {
      event: 'MESSAGES_UPSERT',
      instance: 'demo',
      data: {
        key: {id, remoteJid: '5511999990001@s.whatsapp.net', fromMe: false},
        pushName: PUSH_NAME,
        messageTimestamp: 1780000000,
        message: {conversation: 'Mãe, troquei de número. Preciso fazer um Pix urgente.'},
      },
    },
  })).json()
  const run = Date.now()

  await request.post(`${api}/consent/revoke`, {data: {}})
  await mockAuth(page, 'admin')
  await page.goto('/whatsapp-setup')
  const status = page.getByTestId('consent-status')
  await expect(status).toContainText('falta autorização')
  expect(await receber(`e2e-${run}-1`)).toMatchObject(DESCARTADA)

  await page.getByLabel('Nome da pessoa protegida').fill('Dona Lúcia')
  await page.getByRole('button', {name: 'Autorizar análise'}).click()
  await expect(status).toContainText('Análise autorizada por Dona Lúcia')
  expect(await receber(`e2e-${run}-2`)).toMatchObject({ignored: false, case_created: true, risk_level: 'high'})

  await page.getByRole('button', {name: 'Revogar autorização'}).click()
  await expect(status).toContainText('falta autorização')
  expect(await receber(`e2e-${run}-3`)).toMatchObject(DESCARTADA)
})
