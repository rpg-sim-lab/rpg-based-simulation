// Stills of the review page, one PNG per asked tick, for a reader who cannot watch it (an agent, a PR body). Local only.
//   REVIEW_RECORD=<review_record.jsonl> REVIEW_TICKS=0,500,900 [REVIEW_BODY=18] npx playwright test -c playwright.review.config.ts
// Without REVIEW_BODY the stills show the whole world. A tick that is not in the record is reported and gets no PNG.
import path from 'node:path'
import { expect, test } from '@playwright/test'

const record = path.resolve(process.env.REVIEW_RECORD ?? '../tests/fixtures/review_record/frontier_living_world_42.jsonl')
const body = process.env.REVIEW_BODY ?? ''

test('stills of the asked ticks', async ({ page }) => {
  await page.goto('/review.html')
  const started = Date.now()
  await page.getByTestId('file').setInputFiles(record)
  const slider = page.getByTestId('slider')
  await expect(slider).toBeVisible({ timeout: 300_000 })
  console.log(`opened in ${Date.now() - started} ms`)

  const first = Number(await slider.getAttribute('min'))
  const last = Number(await slider.getAttribute('max'))
  await page.getByTestId('speed').selectOption('100')
  await page.getByRole('button', { name: 'play' }).click()
  await page.waitForTimeout(5000)
  console.log(`playback at 100 ticks/s reached tick ${await page.getByTestId('tick').textContent()} of ${last} after 5 s`)

  if (body) {
    await page.getByTestId('body').selectOption(body)
    await page.getByTestId('zoom').selectOption('1')
  }
  const asked = (process.env.REVIEW_TICKS ?? String(Math.floor((first + last) / 2))).split(',').map(Number)
  for (const tick of asked) {
    if (tick < first || tick > last) {
      console.log(`tick ${tick} is missing: the record holds ticks ${first} to ${last}`)
      continue
    }
    await slider.fill(String(tick))
    if (await page.getByTestId('gap').count()) {
      console.log(`tick ${tick} is missing: ${await page.getByTestId('gap').textContent()}`)
      continue
    }
    await page.screenshot({ path: `e2e-artifacts/review/${body ? `body-${body}` : 'world'}-tick-${tick}.png` })
  }
})
