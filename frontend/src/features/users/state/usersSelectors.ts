import { createSelector } from '@reduxjs/toolkit'
import { usersState } from './usersSlice'

export const selectUsers = createSelector([usersState], (state) => state.items)
export const selectUser = createSelector([usersState], (state) => state.selected)
export const selectUsersStatus = createSelector([usersState], (state) => state.status)
export const selectUsersError = createSelector([usersState], (state) => state.error)
