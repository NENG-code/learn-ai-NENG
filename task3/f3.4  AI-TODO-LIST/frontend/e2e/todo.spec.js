import { test, expect } from '@playwright/test'

test('待办事项前端核心流程：新增、搜索、按 ID 查询、完成、改标签、删除', async ({ page }) => {
  const title = `E2E自动化测试-${Date.now()}`
  await page.goto('/')

  await page.getByPlaceholder('今天准备完成什么？').fill(title)
  await page.getByRole('button', { name: '＋ 添加事项' }).click()
  let row = page.getByTestId('todo-row').filter({ hasText: title })
  await expect(row).toBeVisible()

  const editedTitle = `${title}（已编辑）`
  let promptCount = 0
  page.on('dialog', async dialog => {
    if (dialog.type() === 'prompt') {
      await dialog.accept(promptCount++ === 0 ? editedTitle : 'E2E编辑后的描述')
    } else {
      await dialog.accept()
    }
  })
  await row.getByRole('button', { name: '编辑', exact: true }).click()
  row = page.getByTestId('todo-row').filter({ hasText: editedTitle })
  await expect(row).toContainText('E2E编辑后的描述')

  const idText = await row.locator('.meta').innerText()
  const id = idText.match(/#(\d+)/)?.[1]
  expect(id).toBeTruthy()

  await page.getByPlaceholder('输入事项 ID').fill(id)
  await page.getByRole('button', { name: '按 ID 查询' }).click()
  await expect(page.getByTestId('todo-title')).toHaveText(editedTitle)

  await row.getByRole('button', { name: '设为完成' }).click()
  await expect(row).toHaveClass(/done/)

  await row.getByRole('button', { name: '修改标签' }).click()
  await page.getByPlaceholder('输入新标签').fill('紧急')
  await row.getByRole('button', { name: '保存' }).click()
  await expect(row).toContainText('紧急')

  await row.getByRole('button', { name: '删除' }).click()
  await expect(row).toHaveCount(0)
})
