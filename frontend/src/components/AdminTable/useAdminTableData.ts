import { useCallback, useEffect, useState } from 'react'
import type { GridPaginationModel } from '@mui/x-data-grid'
import type { SearchPage } from '../../app/pagination'
import type { AdminSearch } from './AdminTable'

type AsyncResult<T> = { unwrap: () => Promise<T> }

export function useAdminTableData<Row extends { id: number }>(
  list: (page: SearchPage) => AsyncResult<Row[]>,
  deleteRow: (id: number) => AsyncResult<unknown>,
) {
  const [rows, setRows] = useState<Row[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [hasNextPage, setHasNextPage] = useState(false)
  const [model, setModel] = useState<GridPaginationModel>({ page: 0, pageSize: 10 })
  const [search, setSearch] = useState<AdminSearch>({ search: '' })
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    let active = true
    setLoading(true)
    setError(null)
    list({
      limit: model.pageSize + 1,
      offset: model.page * model.pageSize,
      search: search.search,
      id: search.id,
    }).unwrap().then((items) => {
      if (!active) return
      if (!items.length && model.page > 0) {
        setModel((previous) => ({ ...previous, page: previous.page - 1 }))
        return
      }
      setRows(items.slice(0, model.pageSize))
      setHasNextPage(items.length > model.pageSize)
      setLoading(false)
    }).catch((reason: unknown) => {
      if (!active) return
      setRows([])
      setHasNextPage(false)
      setError(reason instanceof Error ? reason.message :
        typeof reason === 'object' && reason !== null && 'message' in reason && typeof reason.message === 'string'
          ? reason.message : 'Could not load rows')
      setLoading(false)
    })
    return () => { active = false }
  }, [list, model, search, revision])

  const onSearch = useCallback((value: AdminSearch) => {
    setModel((previous) => ({ ...previous, page: 0 }))
    setSearch(value)
  }, [])
  const onDelete = useCallback(async (id: number) => { await deleteRow(id).unwrap() }, [deleteRow])
  const onDeleted = useCallback(() => setRevision((value) => value + 1), [])

  return { rows, loading, error, onSearch, onDelete, onDeleted, pagination: { model, onChange: setModel, hasNextPage } }
}
