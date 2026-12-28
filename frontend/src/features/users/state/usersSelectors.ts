import { createSelector } from '@reduxjs/toolkit'
import { usersState } from './usersSlice'

export const selectUsers = createSelector([usersState], (state) => state.items)
export const selectUser = createSelector([usersState], (state) => state.selected)
export const selectUsersStatus = createSelector([usersState], (state) => state.status)
export const selectUsersError = createSelector([usersState], (state) => state.error)
export const selectUserStats = createSelector([usersState], (state) => state.stats)
export const selectUserStatsStatus = createSelector([usersState], (state) => state.statsStatus)
export const selectUserStatsError = createSelector([usersState], (state) => state.statsError)
