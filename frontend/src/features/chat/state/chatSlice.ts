import { createAsyncThunk, createSlice, isAnyOf } from '@reduxjs/toolkit'
import { post, request } from '../../../app/api'
import type { RootState } from '../../../app/store'
import { getCurrentUser, logout, verify2FA } from '../../auth/state/authSlice'

export type ChatMessage = { role: 'user' | 'assistant'; content: string; replyFailed?: boolean }
export type SendMessage = { message: string; consent_to_save?: boolean }
type ChatResponse = { reply: string; conversation_id: number; is_new: boolean }

export const loadConversationMessages = createAsyncThunk(
  'chat/loadConversationMessages',
  (id: number) => request<ChatMessage[]>(`/conversations/mine/${id}/messages`),
)

export const sendMessage = createAsyncThunk<ChatResponse, SendMessage, { state: RootState }>(
  'chat/sendMessage',
  (body, { getState }) => {
    const state = getState()
    const conversationId = state.authReducer.isAuthenticated
      ? state.chatReducer.conversationId
      : null
    return post<ChatResponse>('/chat', {
      ...body,
      ...(conversationId === null ? {} : { conversation_id: conversationId }),
    })
  },
  { condition: (_, { getState }) => {
    const chat = getState().chatReducer
    return chat.status !== 'loading' && chat.historyLoaded
  } },
)

type ChatState = {
  messages: ChatMessage[]
  conversationId: number | null
  status: 'idle' | 'loading' | 'loadingHistory' | 'succeeded' | 'failed'
  error: string | null
  requestId: string | null
  historyLoaded: boolean
}
const initialState: ChatState = {
  messages: [], conversationId: null, status: 'idle', error: null, requestId: null, historyLoaded: true,
}

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    startNewChat: () => ({ ...initialState, messages: [] }),
  },
  extraReducers: (builder) => {
    builder
      .addCase(loadConversationMessages.pending, (state, action) => {
        state.conversationId = action.meta.arg
        state.messages = []
        state.status = 'loadingHistory'
        state.historyLoaded = false
        state.error = null
        state.requestId = action.meta.requestId
      })
      .addCase(loadConversationMessages.fulfilled, (state, action) => {
        if (state.requestId !== action.meta.requestId) return
        state.messages = action.payload
        state.status = 'succeeded'
        state.historyLoaded = true
        state.requestId = null
      })
      .addCase(loadConversationMessages.rejected, (state, action) => {
        if (state.requestId !== action.meta.requestId) return
        state.status = 'failed'
        state.error = action.error.message ?? 'Could not load conversation'
        state.requestId = null
      })
      .addCase(sendMessage.pending, (state, action) => {
        state.status = 'loading'
        state.error = null
        state.requestId = action.meta.requestId
        state.messages.push({ role: 'user', content: action.meta.arg.message.trim() })
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        if (state.requestId !== action.meta.requestId) return
        state.messages.push({ role: 'assistant', content: action.payload.reply })
        state.conversationId = action.payload.conversation_id
        state.status = 'succeeded'
        state.requestId = null
      })
      .addCase(sendMessage.rejected, (state, action) => {
        if (state.requestId !== action.meta.requestId) return
        const message = state.messages[state.messages.length - 1]
        if (message?.role === 'user') message.replyFailed = true
        state.status = 'failed'
        state.error = action.error.message ?? 'Request failed'
        state.requestId = null
      })
      .addCase(getCurrentUser.rejected, (_, action) => {
        if (action.payload === 'unauthenticated') return initialState
      })
      .addMatcher(isAnyOf(logout.fulfilled, verify2FA.fulfilled), () => initialState)
  },
})

export const chatState = (state: RootState) => state.chatReducer
export const { startNewChat } = chatSlice.actions
export default chatSlice.reducer
