import { useCallback } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import type { AppDispatch } from '../../../app/store'
import type { Range } from '../../../components/TimeSeriesBarChart/TimeSeriesBarChart'
import { deleteVisitor, getVisitor, getVisitors, loadVisitorStats, updateVisitor } from './visitorsSlice'
import type { VisitorPage, VisitorUpdate } from './visitorsSlice'
import { selectVisitor, selectVisitors, selectVisitorsError, selectVisitorsNeedRefresh, selectVisitorsStatus, selectVisitorStats, selectVisitorStatsStatus, selectVisitorStatsError } from './visitorsSelectors'

export const useSelectVisitors = () => useSelector(selectVisitors)
export const useSelectVisitor = () => useSelector(selectVisitor)
export const useSelectVisitorsStatus = () => useSelector(selectVisitorsStatus)
export const useSelectVisitorsError = () => useSelector(selectVisitorsError)
export const useSelectVisitorsNeedRefresh = () => useSelector(selectVisitorsNeedRefresh)
export const useSelectVisitorStats = () => useSelector(selectVisitorStats)
export const useSelectVisitorStatsStatus = () => useSelector(selectVisitorStatsStatus)
export const useSelectVisitorStatsError = () => useSelector(selectVisitorStatsError)

export const useLoadVisitorStats = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((range: Range) => dispatch(loadVisitorStats(range)), [dispatch])
}

export const useGetVisitors = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((page: VisitorPage = {}) => dispatch(getVisitors(page)), [dispatch])
}
export const useGetVisitor = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((id: number) => dispatch(getVisitor(id)), [dispatch])
}
export const useUpdateVisitor = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((id: number, body: VisitorUpdate) => dispatch(updateVisitor({ id, body })), [dispatch])
}
export const useDeleteVisitor = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((id: number) => dispatch(deleteVisitor(id)), [dispatch])
}
