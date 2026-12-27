import { useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { Alert, Box, Button, Paper, Stack, TextField } from '@mui/material'
import { DataGrid, GRID_CHECKBOX_SELECTION_FIELD } from '@mui/x-data-grid'
import type { GridColDef, GridPaginationModel, GridRowId, GridRowSelectionModel, GridValidRowModel } from '@mui/x-data-grid'
import { collectSelectedCopyValues, writeSelectedCopyValues } from './copySelection'

export type AdminSearch = { search: string; id?: number }

type Props<Row extends GridValidRowModel & { id: number }> = {
  columns: GridColDef<Row>[]
  rows: Row[]
  searchLabel?: string
  onSearch?: (search: AdminSearch) => void
  onDelete?: (id: number) => Promise<void>
  onDeleted?: () => void
  onRowClick?: (row: Row) => void
  getCopyText?: (row: Row) => string
  deleteWarning?: string
  loading?: boolean
  error?: string | null
  pagination?: {
    model: GridPaginationModel
    onChange: (model: GridPaginationModel) => void
    hasNextPage: boolean
  }
  autoRowHeight?: boolean
}

export default function AdminTable<Row extends GridValidRowModel & { id: number }>({
  columns, rows, searchLabel, onSearch, onDelete, onDeleted, onRowClick, getCopyText, deleteWarning, loading = false, error, pagination, autoRowHeight,
}: Props<Row>) {
  const [text, setText] = useState('')
  const [id, setId] = useState('')
  const [searchError, setSearchError] = useState('')
  const [deleteError, setDeleteError] = useState('')
  const [deleting, setDeleting] = useState(false)
  const [selection, setSelection] = useState<GridRowSelectionModel>({ type: 'include', ids: new Set() })
  const [selectedCopyValues, setSelectedCopyValues] = useState<Map<GridRowId, string>>(new Map())
  const [copyMessage, setCopyMessage] = useState('')
  const [copyError, setCopyError] = useState('')
  const [copying, setCopying] = useState(false)
  const paginationMeta = useMemo(() => ({ hasNextPage: pagination?.hasNextPage ?? false }), [pagination?.hasNextPage])

  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmedId = id.trim()
    const parsedId = Number(trimmedId)
    if (trimmedId && (!/^\d+$/.test(trimmedId) || !Number.isSafeInteger(parsedId) || parsedId < 1)) {
      setSearchError('Enter a valid positive integer ID.')
      return
    }
    setSearchError('')
    setSelection({ type: 'include', ids: new Set() })
    setSelectedCopyValues(new Map())
    setCopyMessage('')
    setCopyError('')
    onSearch?.({ search: text.trim(), ...(trimmedId ? { id: parsedId } : {}) })
  }

  async function copySelected() {
    if (!getCopyText || !selection.ids.size) return
    setCopyMessage('')
    setCopyError('')
    if ([...selection.ids].some((rowId) => !selectedCopyValues.has(rowId))) {
      setCopyError('Some selected questions could not be found. Please reselect them.')
      return
    }
    if (!navigator.clipboard?.writeText) {
      setCopyError('Clipboard access is unavailable. Use HTTPS or localhost and check your browser settings.')
      return
    }
    setCopying(true)
    try {
      await writeSelectedCopyValues(selection.ids, selectedCopyValues, navigator.clipboard)
      setCopyMessage(`Copied ${selection.ids.size} selected question(s).`)
    } catch {
      setCopyError('Could not copy questions. Check your browser clipboard permissions and try again.')
    } finally {
      setCopying(false)
    }
  }

  async function deleteSelected() {
    if (!onDelete) return
    const ids = [...selection.ids].filter((value): value is number => typeof value === 'number')
    const warning = deleteWarning ? `\n\n${deleteWarning}` : ''
    const acrossPages = getCopyText && pagination ? ' This includes selections on other pages.' : ''
    if (!ids.length || !window.confirm(`Delete ${ids.length} selected row(s)?${acrossPages}${warning}`)) return
    setDeleting(true)
    setDeleteError('')
    const failures: string[] = []
    const failedIds = new Set<number>()
    for (const rowId of ids) {
      try {
        await onDelete(rowId)
      } catch (reason) {
        failedIds.add(rowId)
        const message = reason instanceof Error ? reason.message :
          typeof reason === 'object' && reason !== null && 'message' in reason && typeof reason.message === 'string'
            ? reason.message : 'Request failed'
        failures.push(`${rowId}: ${message}`)
      }
    }
    setSelection({ type: 'include', ids: failedIds })
    setSelectedCopyValues((previous) => collectSelectedCopyValues(rows, failedIds, previous, getCopyText))
    setCopyMessage('')
    setCopyError('')
    if (failures.length) setDeleteError(`Could not delete: ${failures.join('; ')}`)
    if (failedIds.size < ids.length) onDeleted?.()
    setDeleting(false)
  }

  return (
    <Paper sx={{ width: '100%', p: 2 }}>
      {(onSearch || onDelete || getCopyText) && <Box component="form" onSubmit={search}>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ mb: 2 }}>
          {onSearch && <>
            <TextField label={searchLabel} value={text} onChange={(event) => setText(event.target.value)} slotProps={{ htmlInput: { maxLength: 200 } }} />
            <TextField label="ID" value={id} onChange={(event) => setId(event.target.value)} error={!!searchError} helperText={searchError} />
            <Button type="submit" variant="contained" disabled={deleting}>Search</Button>
          </>}
          {onDelete && <Button color="error" variant="outlined" onClick={deleteSelected} disabled={loading || deleting || selection.ids.size === 0}>
            Delete selected ({selection.ids.size})
          </Button>}
          {getCopyText && <Button type="button" variant="outlined" onClick={copySelected} disabled={loading || deleting || copying || selection.ids.size === 0}>
            Copy selected ({selection.ids.size})
          </Button>}
        </Stack>
      </Box>}
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      {deleteError && <Alert severity="error" sx={{ mb: 2 }}>{deleteError}</Alert>}
      {copyError && <Alert severity="error" role="alert" sx={{ mb: 2 }}>{copyError}</Alert>}
      {copyMessage && <Alert severity="success" role="status" sx={{ mb: 2 }}>{copyMessage}</Alert>}
      <Box sx={{ height: 500, width: '100%' }}>
        <DataGrid<Row>
          rows={rows}
          columns={columns}
          getRowHeight={autoRowHeight ? () => 'auto' : undefined}
          checkboxSelection={!!onDelete || !!getCopyText}
          disableRowSelectionExcludeModel
          keepNonExistentRowsSelected={!!getCopyText}
          disableRowSelectionOnClick
          disableColumnFilter
          disableColumnSorting={!!pagination}
          rowSelectionModel={selection}
          onRowSelectionModelChange={(next) => {
            setSelection(next)
            setSelectedCopyValues((previous) => collectSelectedCopyValues(rows, next.ids, previous, getCopyText))
            setCopyMessage('')
            setCopyError('')
          }}
          onRowClick={(params, event) => {
            if (!onRowClick || loading || deleting) return
            if (event.target instanceof Element && event.target.closest('button, a, input, select, textarea, [role="button"], [role="checkbox"], .MuiDataGrid-cellCheckbox')) return
            onRowClick(params.row)
          }}
          onCellKeyDown={(params, event) => {
            if (!onRowClick || loading || deleting || event.key !== 'Enter' || params.field === GRID_CHECKBOX_SELECTION_FIELD) return
            if (event.target instanceof Element && event.target.closest('button, a, input, select, textarea, [role="button"], [role="checkbox"]')) return
            event.defaultMuiPrevented = true
            event.preventDefault()
            onRowClick(params.row)
          }}
          sx={onRowClick ? { '& .MuiDataGrid-row': { cursor: 'pointer' } } : undefined}
          loading={loading || deleting}
          {...(pagination ? {
            paginationMode: 'server' as const,
            rowCount: loading || pagination.hasNextPage
              ? -1
              : pagination.model.page * pagination.model.pageSize + rows.length,
            paginationMeta,
            paginationModel: pagination.model,
            onPaginationModelChange: (model: GridPaginationModel) => {
              if (!getCopyText) setSelection({ type: 'include', ids: new Set() })
              pagination.onChange(model)
            },
            pageSizeOptions: [10, 25, 50],
          } : {})}
        />
      </Box>
    </Paper>
  )
}
