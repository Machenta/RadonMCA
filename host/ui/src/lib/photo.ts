export const MAX_SIZE = 20 * 1024 * 1024
const MAX_SIDE = 2560

export const isPhoto = (name: string) => /\.(jpe?g|png|webp|gif)$/i.test(name)
export const fileSize = (bytes: number) =>
  bytes < 1e6 ? `${Math.max(1, Math.round(bytes / 1e3))} KB` : `${(bytes / 1e6).toFixed(1)} MB`

/** The size that fits the limit without changing the proportions. Small photos stay as they are. */
export function fitted(width: number, height: number) {
  const scale = Math.min(1, MAX_SIDE / Math.max(width, height))
  return { width: Math.max(1, Math.round(width * scale)), height: Math.max(1, Math.round(height * scale)) }
}

/** Phone photos become a few hundred KB, without the location stored in them. Other files are not changed. */
export async function prepare(file: File): Promise<{ name: string; body: Blob }> {
  const original = { name: file.name, body: file }
  if (!/^image\/(jpeg|hei[cf])$/.test(file.type) && !/\.(jpe?g|hei[cf])$/i.test(file.name)) return original
  try {
    const image = await createImageBitmap(file)
    const canvas = Object.assign(document.createElement('canvas'), fitted(image.width, image.height))
    canvas.getContext('2d')!.drawImage(image, 0, 0, canvas.width, canvas.height)
    image.close()
    const body = await new Promise<Blob | null>(done => canvas.toBlob(done, 'image/jpeg', .85))
    return body ? { name: file.name.replace(/\.[^.]*$/, '') + '.jpg', body } : original
  } catch { return original } // a format this browser cannot read
}
