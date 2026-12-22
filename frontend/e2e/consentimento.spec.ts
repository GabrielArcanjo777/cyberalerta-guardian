import {test, expect} from '@playwright/test'
import {mockAuth} from './auth-helpers'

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
