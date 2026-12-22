import {test, expect} from '@playwright/test'

/**
 * A home não pode ter erro de hidratação. Um overlay de diagnóstico só de dev
 * lia `window`/`localStorage` durante o render e quebrava a hidratação em todo
 * carregamento de "/", o que também deixava os testes de animação instáveis.
 */
test('home hidrata sem erro e sem overlay de diagnóstico', async ({page}) => {
  const errors: string[] = []
  page.on('pageerror', err => errors.push(err.message))

  await page.goto('/')
  await expect(page.locator('h1').first()).toBeVisible()
  await page.waitForTimeout(1000)

  expect(errors.filter(message => /hydrat/i.test(message))).toEqual([])
  await expect(page.getByText('Motion pref:')).toHaveCount(0)
})
