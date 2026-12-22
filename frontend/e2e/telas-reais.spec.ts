import {test, expect, type Page} from '@playwright/test'
import {mockAuth} from './auth-helpers'

/**
 * Estas telas já mostraram resultado fixo porque chamavam rotas que não
 * existiam. Aqui elas falam com o backend de verdade, sem mock.
 */
async function analisar(page: Page, texto: string){
  // Preencher antes da hidratação mistura o texto novo com o exemplo da tela.
  await page.waitForLoadState('networkidle')
  await page.getByLabel('Mensagem suspeita').fill(texto)
  await page.getByLabel('O que a mensagem pede').selectOption('link')
  await page.getByLabel('Quero compartilhar este trecho para análise').check()
  await page.getByRole('button', {name: 'Analisar mensagem'}).click()
}

test('/intake esconde CPF, telefone e e-mail', async ({page}) => {
  await page.goto('/intake')
  await page.getByRole('button', {name: 'Ver texto sem os dados'}).click()

  const texto = page.getByTestId('intake-text')
  await expect(texto).toContainText('[CPF]')
  await expect(texto).not.toContainText('123.456.789-00')
  await expect(texto).not.toContainText('exemplo@email.com')
})

test('/intake só analisa com o consentimento marcado', async ({page}) => {
  await page.goto('/intake')
  await page.getByRole('button', {name: 'Analisar mensagem'}).click()
  await expect(page.getByRole('alert').filter({hasText: 'compartilhar'})).toBeVisible()
  await expect(page.getByTestId('analysis-result')).toHaveCount(0)
})

test('/intake muda o resultado conforme o texto', async ({page}) => {
  await page.goto('/intake')
  await analisar(page, 'Banco XYZ: seu cartão foi bloqueado. Envie o código do SMS para desbloquear.')
  await expect(page.getByTestId('analysis-result')).toContainText('65')

  await analisar(page, 'Oi, chego em casa umas 19h.')
  await expect(page.getByTestId('intake-text')).toContainText('19h')
  await expect(page.getByTestId('analysis-result')).not.toContainText('65')
})

test('/intake avisa quando o backend não responde, sem inventar resultado', async ({page}) => {
  await page.route('**/intake/analyze', route => route.abort())
  await page.goto('/intake')
  await analisar(page, 'Mensagem qualquer')
  await expect(page.getByRole('alert').filter({hasText: 'nada foi analisado'})).toBeVisible()
  await expect(page.getByTestId('analysis-result')).toHaveCount(0)
})

test('/before-pix mostra o resultado real do backend', async ({page}) => {
  await page.goto('/before-pix')
  await page.getByRole('button', {name: 'Analisar com Guardian'}).click()
  const resultado = page.getByTestId('analysis-result')
  await expect(resultado).toContainText('falso familiar pedindo Pix')
  await expect(resultado).toContainText('Mensagem para Gabriel')
})

test('/before-pix avisa quando o backend não responde, sem inventar resultado', async ({page}) => {
  await page.route('**/analyze', route => route.abort())
  await page.goto('/before-pix')
  await page.getByRole('button', {name: 'Analisar com Guardian'}).click()
  await expect(page.getByRole('alert').filter({hasText: 'nada foi analisado'})).toBeVisible()
  await expect(page.getByTestId('analysis-result')).toHaveCount(0)
})

test('/recovery monta o plano conforme o que aconteceu', async ({page}) => {
  await page.goto('/recovery')
  await page.getByLabel(/Fiz Pix ou transferência/).check()
  await page.getByRole('button', {name: /Gerar plano/}).click()
  await expect(page.getByTestId('recovery-plan')).toContainText('Ligar para o banco')
  await expect(page.getByTestId('recovery-plan')).not.toContainText('antivírus')
})

test('/integrations mostra o estado lido do backend', async ({page}) => {
  await page.goto('/integrations')
  await expect(page.getByTestId('channel-n8n')).toHaveAttribute('data-state', 'ready')
  await expect(page.getByTestId('channel-simulator')).toHaveAttribute('data-state', 'ready')
  await expect(page.getByTestId('channel-evolution')).toHaveAttribute('data-state', /ready|not_configured/)
})

test('/integrations mostra canal sem resposta quando a API cai', async ({page}) => {
  await page.route('**/integrations/n8n/health', route => route.abort())
  await page.goto('/integrations')
  await expect(page.getByTestId('channel-n8n')).toHaveAttribute('data-state', 'offline')
})

test('/ml-lab leva para a análise real', async ({page}) => {
  await page.goto('/ml-lab')
  await expect(page).toHaveURL(/\/before-pix$/)
})

test('/assisted-demo troca os sinais e a soma conforme a mensagem', async ({page}) => {
  await page.goto('/assisted-demo')
  const resultado = page.getByTestId('demo-result')
  await expect(resultado).toContainText('Número novo')

  await page.getByRole('radio', {name: /Você ganhou um prêmio/}).check()
  await expect(resultado).toContainText('45')
  await expect(resultado).toContainText('ninguém é avisado')
})

for(const rota of ['/', '/assisted-demo', '/before-pix', '/intake', '/integrations', '/whatsapp-setup']){
  test(`${rota} cabe na tela do celular`, async ({page}) => {
    await mockAuth(page, 'admin')
    await page.setViewportSize({width: 375, height: 740})
    await page.goto(rota)
    await expect(page.getByRole('heading', {level: 1})).toBeVisible()
    const sobra = await page.evaluate(() => {
      const largura = document.documentElement.clientWidth
      return [...document.querySelectorAll('main h1, main h2, main p, main button, main input')]
        .filter(el => el.getBoundingClientRect().right > largura + 1).length
    })
    expect(sobra).toBe(0)
  })
}
