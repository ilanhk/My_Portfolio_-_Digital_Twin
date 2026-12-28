import { createSelector } from '@reduxjs/toolkit'
import { visitorsState } from './visitorsSlice'

export const selectVisitors = createSelector([visitorsState], (state) => state.items)
export const selectVisitor = createSelector([visitorsState], (state) => state.selected)
export const selectVisitorsStatus = createSelector([visitorsState], (state) => state.status)
export const selectVisitorsError = createSelector([visitorsState], (state) => state.error)
export const selectVisitorsNeedRefresh = createSelector([visitorsState], (state) => state.needsRefresh)
export const selectVisitorStats = createSelector([visitorsState], (state) => state.stats)
export const selectVisitorStatsStatus = createSelector([visitorsState], (state) => state.statsStatus)
export const selectVisitorStatsError = createSelector([visitorsState], (state) => state.statsError)
