import { useCallback } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import type { AppDispatch } from '../../../app/store'
import { deleteUser, getUser, getUsers, updateUser } from './usersSlice'
import type { UserPage, UserUpdate } from './usersSlice'
import { selectUser, selectUsers, selectUsersError, selectUsersStatus } from './usersSelectors'

export const useSelectUsers = () => useSelector(selectUsers)
export const useSelectUser = () => useSelector(selectUser)
export const useSelectUsersStatus = () => useSelector(selectUsersStatus)
export const useSelectUsersError = () => useSelector(selectUsersError)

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
