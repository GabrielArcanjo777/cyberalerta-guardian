import {test, expect} from '@playwright/test'

/**
 * O backend não tem POST /analisar. A tela não pode apresentar o resultado
 * fixo de fallback como se fosse análise real (interface cenográfica).
 */
test('ml-lab avisa que o resultado é demonstrativo quando o endpoint não existe', async ({page}) => {
  await page.goto('/ml-lab')

  await expect(page.getByTestId('ml-lab-mock-notice')).toHaveCount(0)
  await page.getByRole('button', {name: 'Analisar texto'}).click()

  await expect(page.getByTestId('ml-lab-mock-notice')).toBeVisible()
  await expect(page.getByTestId('ml-lab-mock-notice')).toContainText('Modo demonstração')
})
