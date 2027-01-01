import { expect, test } from 'vitest'
import { fileSize, fitted, isPhoto } from './photo'

test('photos shrink to fit and keep their proportions', () => {
  expect(fitted(4032, 3024)).toEqual({ width: 2560, height: 1920 })
  expect(fitted(3024, 4032)).toEqual({ width: 1920, height: 2560 })
  expect(fitted(800, 600)).toEqual({ width: 800, height: 600 })
  expect(fitted(100000, 2)).toEqual({ width: 2560, height: 1 })
})
test('files are told apart and sized', () => {
  expect(['a.JPG', 'b.webp', 'c.heic', 'd.pdf', 'jpg'].map(isPhoto)).toEqual([true, true, false, false, false])
  expect([10, 340_000, 2_540_000].map(fileSize)).toEqual(['1 KB', '340 KB', '2.5 MB'])
})
