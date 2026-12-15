import { createSelector } from '@reduxjs/toolkit'
import { chatState } from './chatSlice'

export const selectChatMessages = createSelector([chatState], (state) => state.messages)
export const selectChatConversationId = createSelector([chatState], (state) => state.conversationId)
export const selectChatStatus = createSelector([chatState], (state) => state.status)
export const selectChatError = createSelector([chatState], (state) => state.error)
