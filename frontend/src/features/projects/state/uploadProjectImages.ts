type UploadImage = (projectId: number, file: File) => { unwrap: () => Promise<unknown> }

export async function uploadProjectImages(projectId: number, files: File[], upload: UploadImage) {
  const failed: File[] = []
  const errors: string[] = []
  for (const file of files) {
    try {
      await upload(projectId, file).unwrap()
    } catch (reason) {
      failed.push(file)
      const message = reason && typeof reason === 'object' && 'message' in reason && typeof reason.message === 'string'
        ? reason.message : 'Upload failed'
      errors.push(`${file.name}: ${message}`)
    }
  }
  return { failed, errors }
}
