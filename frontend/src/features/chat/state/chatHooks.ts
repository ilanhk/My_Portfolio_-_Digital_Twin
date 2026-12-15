import { useCallback } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import type { AppDispatch } from '../../../app/store'
import { sendMessage } from './chatSlice'
import type { SendMessage } from './chatSlice'
import { selectChatConversationId, selectChatError, selectChatMessages, selectChatStatus } from './chatSelectors'

export const useSelectChatMessages = () => useSelector(selectChatMessages)
export const useSelectChatConversationId = () => useSelector(selectChatConversationId)
export const useSelectChatStatus = () => useSelector(selectChatStatus)
export const useSelectChatError = () => useSelector(selectChatError)

export const useSendMessage = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((body: SendMessage) => dispatch(sendMessage(body)), [dispatch])
}
