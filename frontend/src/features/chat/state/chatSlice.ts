import { createAsyncThunk, createSlice, isAnyOf } from '@reduxjs/toolkit'
import { post } from '../../../app/api'
import type { RootState } from '../../../app/store'
import { getCurrentUser, logout, verify2FA } from '../../auth/state/authSlice'

export type ChatMessage = { role: 'user' | 'assistant'; content: string; replyFailed?: boolean }
export type SendMessage = { message: string; consent_to_save?: boolean }
type ChatResponse = { reply: string; conversation_id: number }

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
  { condition: (_, { getState }) => getState().chatReducer.status !== 'loading' },
)

type ChatState = {
  messages: ChatMessage[]
  conversationId: number | null
  status: 'idle' | 'loading' | 'succeeded' | 'failed'
  error: string | null
  requestId: string | null
}
const initialState: ChatState = {
  messages: [], conversationId: null, status: 'idle', error: null, requestId: null,
}

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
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
export default chatSlice.reducer
