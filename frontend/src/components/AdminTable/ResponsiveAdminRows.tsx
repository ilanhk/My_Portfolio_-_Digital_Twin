import { Box, Button, Checkbox, FormControlLabel, MenuItem, Stack, TextField } from '@mui/material'
import type { GridColDef, GridPaginationModel, GridRowId, GridValidRowModel } from '@mui/x-data-grid'

type Props<Row extends GridValidRowModel & { id: number }> = {
  columns: GridColDef<Row>[]
  rows: Row[]
  selected: Set<GridRowId>
  selectable: boolean
  busy: boolean
  hasError: boolean
  onSelectionChange: (ids: Set<GridRowId>) => void
  onRowClick?: (row: Row) => void
  pagination?: {
    model: GridPaginationModel
    onChange: (model: GridPaginationModel) => void
    hasNextPage: boolean
  }
}

function displayValue(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—'
  if (Array.isArray(value)) return value.map(displayValue).join(', ')
  if (typeof value === 'object') {
    const entries = Object.entries(value)
    return entries.length ? entries.map(([key, item]) => `${key}: ${displayValue(item)}`).join(' | ') : '—'
  }
  return String(value)
}

export default function ResponsiveAdminRows<Row extends GridValidRowModel & { id: number }>({
  columns, rows, selected, selectable, busy, hasError, onSelectionChange, onRowClick, pagination,
}: Props<Row>) {
  const selectedOnPage = rows.filter((row) => selected.has(row.id)).length

  function selectPage(checked: boolean) {
    const next = new Set(selected)
    for (const row of rows) {
      if (checked) next.add(row.id)
      else next.delete(row.id)
    }
    onSelectionChange(next)
  }

  return (
    <Box sx={{ minWidth: 0, overflowWrap: 'anywhere' }}>
      {selectable && rows.length > 0 && (
        <FormControlLabel
          control={<Checkbox checked={selectedOnPage === rows.length} indeterminate={selectedOnPage > 0 && selectedOnPage < rows.length} disabled={busy} onChange={(event) => selectPage(event.target.checked)} />}
          label="Select all rows on this page"
        />
      )}
      {busy && <p role="status">Working...</p>}
      {!busy && !hasError && rows.length === 0 && <p>No rows found.</p>}
      <Stack component="ul" spacing={2} sx={{ listStyle: 'none', p: 0, m: 0 }}>
        {rows.map((row) => (
          <Box component="li" key={row.id} sx={{ border: 1, borderColor: 'divider', borderRadius: 2, p: 2, minWidth: 0 }}>
            {selectable && (
              <FormControlLabel
                control={<Checkbox checked={selected.has(row.id)} disabled={busy} onChange={(event) => {
                  const next = new Set(selected)
                  if (event.target.checked) next.add(row.id)
                  else next.delete(row.id)
                  onSelectionChange(next)
                }} />}
                label={`Select row ${row.id}`}
              />
            )}
            <Box component="dl" sx={{ m: 0, '& dt': { fontWeight: 600, mt: 1 }, '& dd': { m: 0, whiteSpace: 'pre-wrap' } }}>
              {columns.map((column) => (
                <Box key={column.field}>
                  <dt>{column.headerName ?? column.field}</dt>
                  <dd>{displayValue(row[column.field])}</dd>
                </Box>
              ))}
            </Box>
            {onRowClick && <Button sx={{ mt: 1, minHeight: 44 }} disabled={busy} onClick={() => onRowClick(row)}>Open row {row.id}</Button>}
          </Box>
        ))}
      </Stack>
      {pagination && (
        <Stack direction="row" useFlexGap spacing={1} sx={{ mt: 2, flexWrap: 'wrap', alignItems: 'center' }}>
          <Button disabled={busy || pagination.model.page === 0} sx={{ minHeight: 44 }} onClick={() => pagination.onChange({ ...pagination.model, page: pagination.model.page - 1 })}>Previous</Button>
          <span>Page {pagination.model.page + 1}</span>
          <Button disabled={busy || !pagination.hasNextPage} sx={{ minHeight: 44 }} onClick={() => pagination.onChange({ ...pagination.model, page: pagination.model.page + 1 })}>Next</Button>
          <TextField select label="Rows per page" size="small" value={pagination.model.pageSize} disabled={busy} onChange={(event) => pagination.onChange({ page: 0, pageSize: Number(event.target.value) })} sx={{ minWidth: 120 }}>
            {[10, 25, 50].map((size) => <MenuItem key={size} value={size}>{size}</MenuItem>)}
          </TextField>
        </Stack>
      )}
    </Box>
  )
}
