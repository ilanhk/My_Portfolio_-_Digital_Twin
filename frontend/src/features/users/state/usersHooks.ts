import { useCallback } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import type { AppDispatch } from '../../../app/store'
import type { Range } from '../../../components/TimeSeriesBarChart/TimeSeriesBarChart'
import { deleteUser, getUser, getUsers, loadUserStats, updateUser } from './usersSlice'
import type { UserPage, UserUpdate } from './usersSlice'
import { selectUser, selectUsers, selectUsersError, selectUsersStatus, selectUserStats, selectUserStatsStatus, selectUserStatsError } from './usersSelectors'

export const useSelectUsers = () => useSelector(selectUsers)
export const useSelectUser = () => useSelector(selectUser)
export const useSelectUsersStatus = () => useSelector(selectUsersStatus)
export const useSelectUsersError = () => useSelector(selectUsersError)
export const useSelectUserStats = () => useSelector(selectUserStats)
export const useSelectUserStatsStatus = () => useSelector(selectUserStatsStatus)
export const useSelectUserStatsError = () => useSelector(selectUserStatsError)

export const useLoadUserStats = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((range: Range) => dispatch(loadUserStats(range)), [dispatch])
}

export const useGetUsers = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((page: UserPage = {}) => dispatch(getUsers(page)), [dispatch])
}
export const useGetUser = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((id: number) => dispatch(getUser(id)), [dispatch])
}
export const useUpdateUser = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((id: number, body: UserUpdate) => dispatch(updateUser({ id, body })), [dispatch])
}
export const useDeleteUser = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((id: number) => dispatch(deleteUser(id)), [dispatch])
}
