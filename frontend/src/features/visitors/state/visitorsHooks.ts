import { useCallback } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import type { AppDispatch } from '../../../app/store'
import { deleteVisitor, getVisitor, getVisitors, updateVisitor } from './visitorsSlice'
import type { VisitorPage, VisitorUpdate } from './visitorsSlice'
import { selectVisitor, selectVisitors, selectVisitorsError, selectVisitorsNeedRefresh, selectVisitorsStatus } from './visitorsSelectors'

export const useSelectVisitors = () => useSelector(selectVisitors)
export const useSelectVisitor = () => useSelector(selectVisitor)
export const useSelectVisitorsStatus = () => useSelector(selectVisitorsStatus)
export const useSelectVisitorsError = () => useSelector(selectVisitorsError)
export const useSelectVisitorsNeedRefresh = () => useSelector(selectVisitorsNeedRefresh)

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
