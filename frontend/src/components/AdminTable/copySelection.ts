import type { GridRowId } from '@mui/x-data-grid'

export function collectSelectedCopyValues<Row extends { id: number }>(
  rows: Row[],
  ids: Set<GridRowId>,
  previous: Map<GridRowId, string>,
  getCopyText?: (row: Row) => string,
): Map<GridRowId, string> {
  const values = new Map<GridRowId, string>()
  if (!getCopyText) return values
  for (const id of ids) {
    const row = rows.find((item) => item.id === id)
    const value = row ? getCopyText(row) : previous.get(id)
    if (value !== undefined) values.set(id, value)
  }
  return values
}

export async function writeSelectedCopyValues(
  ids: Set<GridRowId>,
  values: Map<GridRowId, string>,
  clipboard: Pick<Clipboard, 'writeText'>,
): Promise<void> {
  const selected = [...ids].map((id) => values.get(id))
  if (selected.some((value) => value === undefined)) {
    throw new Error('Some selected questions could not be found. Please reselect them.')
  }
  await clipboard.writeText(selected.join('\n\n'))
}
