import { createSelector } from '@reduxjs/toolkit'
import { conversationsState } from './conversationsSlice'

export const selectConversations = createSelector([conversationsState], (state) => state.items)
export const selectConversationsStatus = createSelector([conversationsState], (state) => state.status)
export const selectConversationsError = createSelector([conversationsState], (state) => state.error)
export const selectConversationsHasMore = createSelector([conversationsState], (state) => state.hasMore)

export const selectConversationStats = createSelector([conversationsState], (state) => state.stats)
export const selectConversationStatsStatus = createSelector([conversationsState], (state) => state.statsStatus)