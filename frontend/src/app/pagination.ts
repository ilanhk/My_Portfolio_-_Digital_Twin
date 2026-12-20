export type Page = { limit?: number; offset?: number }
export type SearchPage = Page & { search?: string; id?: number }

export function pageQuery(page: SearchPage): string {
  const query = new URLSearchParams()
  if (page.limit !== undefined) query.set('limit', String(page.limit))
  if (page.offset !== undefined) query.set('offset', String(page.offset))
  if (page.search) query.set('search', page.search)
  if (page.id !== undefined) query.set('id', String(page.id))
  const suffix = query.toString()
  return suffix ? `?${suffix}` : ''
}
